"""OFFLINE index build: a normalized dense embedding matrix (vectors.npy) + technical docs (BM25).

Run:  python -m vag_diag.index_build   (requires data/enriched.jsonl from enrich.py)

No FAISS — at 300 rows an in-memory numpy matrix gives exact cosine and a calibrated score.
"""
from __future__ import annotations

import json

import numpy as np

from .config import DOCS_PATH, EMBED_MODEL, INDEX_DIR, VECTORS_PATH
from .enrich import load_enriched


def build_index() -> None:
    from langchain_openai import OpenAIEmbeddings

    records = load_enriched()
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    # Embed the symptom-centric doc; L2-normalize so a dot product == cosine similarity.
    embeddings = OpenAIEmbeddings(model=EMBED_MODEL)
    mat = np.asarray(embeddings.embed_documents([r.symptom_doc() for r in records]), dtype=np.float32)
    mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-8
    np.save(VECTORS_PATH, mat)

    # Persist doc texts (rows aligned to the matrix) for BM25 + record lookup at load time.
    with open(DOCS_PATH, "w") as f:
        for r in records:
            f.write(
                json.dumps(
                    {"id": r.id, "symptom_doc": r.symptom_doc(), "technical_doc": r.technical_doc()}
                )
                + "\n"
            )

    print(f"Indexed {len(records)} records.")
    print(f"  vectors -> {VECTORS_PATH}  shape={mat.shape}")
    print(f"  docs    -> {DOCS_PATH}")


if __name__ == "__main__":
    build_index()
