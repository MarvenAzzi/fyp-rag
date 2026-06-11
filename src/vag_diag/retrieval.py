"""Hybrid retrieval with switchable modes for the eval harness:
vector-only / bm25-only / hybrid / (eval-only) hybrid+reranker.

Dense search is plain in-memory cosine over a normalized embedding matrix (numpy) — exact and
fast at 300 rows. Crucially it yields a CALIBRATED cosine score (real matches ~0.5-0.7, noise
~0.25-0.30) that the agent uses for its ask / commit / no-match decisions.

The Cohere reranker is retained ONLY as an eval comparison mode. The live agent does not use it:
at this corpus size it adds a volatile, uncalibrated relevance score that breaks the no-match gate
(the same good match can score 0.003 or 0.979 depending on phrasing).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, List, Optional

import numpy as np

from .config import (
    COHERE_API_KEY,
    DOCS_PATH,
    EMBED_MODEL,
    ENRICHED_PATH,
    FETCH_K,
    FUSE_K,
    RERANK_MODEL,
    RRF_C,
    TOP_K,
    VECTORS_PATH,
)
from .schemas import EnrichedRecord


@dataclass
class Hit:
    id: str
    record: EnrichedRecord
    score: float  # dense cosine similarity (calibrated) — drives ask/commit/no-match decisions


def _load_records() -> Dict[str, EnrichedRecord]:
    with open(ENRICHED_PATH) as f:
        return {r.id: r for r in (EnrichedRecord(**json.loads(l)) for l in f if l.strip())}


class Retriever:
    def __init__(self) -> None:
        from langchain_community.retrievers import BM25Retriever
        from langchain_openai import OpenAIEmbeddings

        self.records = _load_records()
        self.embeddings = OpenAIEmbeddings(model=EMBED_MODEL)

        # Dense: normalized embedding matrix, row i aligned to self.ids[i].
        docs = [json.loads(l) for l in open(DOCS_PATH) if l.strip()]
        self.ids = [d["id"] for d in docs]
        self.vectors = np.load(VECTORS_PATH).astype(np.float32)  # (N, d), L2-normalized rows

        # Sparse: BM25 over the technical/code doc (exact codes, component ids).
        self.bm25 = BM25Retriever.from_texts(
            [d["technical_doc"] for d in docs],
            metadatas=[{"id": d["id"]} for d in docs],
        )
        self.bm25.k = FETCH_K

        self._co = None
        if COHERE_API_KEY:
            import cohere

            self._co = cohere.Client(COHERE_API_KEY)

    # ---- dense (vector search = cosine over the normalized matrix) --------
    def _cosine(self, query: str) -> np.ndarray:
        qv = np.asarray(self.embeddings.embed_query(query), dtype=np.float32)
        qv /= np.linalg.norm(qv) + 1e-8
        return self.vectors @ qv  # (N,) cosine similarities

    def _vector_ranked(self, sims: np.ndarray, k: int) -> List[str]:
        return [self.ids[i] for i in np.argsort(-sims)[:k]]

    def _bm25_ranked(self, query: str, k: int) -> List[str]:
        return [d.metadata["id"] for d in self.bm25.invoke(query)[:k]]

    @staticmethod
    def _rrf(ranked_lists: List[List[str]], c: int = RRF_C) -> List[str]:
        scores: Dict[str, float] = {}
        for ranked in ranked_lists:
            for rank, _id in enumerate(ranked):
                scores[_id] = scores.get(_id, 0.0) + 1.0 / (c + rank + 1)
        return [i for i, _ in sorted(scores.items(), key=lambda kv: kv[1], reverse=True)]

    # ---- public API ------------------------------------------------------
    def retrieve(self, query: str, method: str = "hybrid", use_reranker: bool = False, k: int = TOP_K) -> List[Hit]:
        sims = self._cosine(query)
        cos = {self.ids[i]: float(sims[i]) for i in range(len(self.ids))}

        if method == "vector":
            ranked = self._vector_ranked(sims, FETCH_K)
        elif method == "bm25":
            ranked = self._bm25_ranked(query, FETCH_K)
        elif method == "hybrid":
            ranked = self._rrf([self._vector_ranked(sims, FETCH_K), self._bm25_ranked(query, FETCH_K)])
        else:
            raise ValueError(f"unknown method: {method!r}")

        ranked = ranked[:FUSE_K]
        if use_reranker:  # eval-only comparison mode
            return self._rerank(query, ranked, k, cos)
        # Every hit carries its dense cosine score regardless of fusion order, so the agent's
        # decision logic always reads a calibrated signal.
        return [Hit(id=i, record=self.records[i], score=cos.get(i, 0.0)) for i in ranked[:k]]

    def _rerank(self, query: str, ids: List[str], k: int, cos: Dict[str, float]) -> List[Hit]:
        if not ids:
            return []
        if self._co is None:  # no key -> degrade to fused order, cosine-scored
            return [Hit(id=i, record=self.records[i], score=cos.get(i, 0.0)) for i in ids[:k]]
        docs = [self.records[i].rerank_doc() for i in ids]
        res = self._co.rerank(model=RERANK_MODEL, query=query, documents=docs, top_n=min(k, len(docs)))
        return [
            Hit(id=ids[r.index], record=self.records[ids[r.index]], score=float(r.relevance_score))
            for r in res.results
        ]

    def by_code(self, kind: str, value) -> Optional[Hit]:
        """Exact lookup for the short-circuit. kind in {'p','vag'}."""
        for r in self.records.values():
            if kind == "p" and r.p_code.upper() == str(value).upper():
                return Hit(id=r.id, record=r, score=1.0)
            if kind == "vag" and r.vag_code == int(value):
                return Hit(id=r.id, record=r, score=1.0)
        return None


@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    """Process-wide singleton (heavy to construct)."""
    return Retriever()
