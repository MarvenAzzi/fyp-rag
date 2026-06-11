"""Retrieval-mode comparison: vector-only / bm25-only / hybrid / hybrid+reranker.

Reports Recall@1/3/5 and MRR per mode and writes eval/results.md.

Run:  python -m eval.retrieval_eval

NOTE: test cases are human-written. Populate eval/eval_queries.jsonl (format in eval/README.md);
this script only provides the harness and the comparison output.
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from vag_diag.retrieval import get_retriever  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
QUERIES = HERE / "eval_queries.jsonl"
RESULTS = HERE / "results.md"

# The five compared conditions: vector only, bm25 only, hybrid (no reranker), hybrid (with reranker).
MODES = [
    ("vector_only", dict(method="vector", use_reranker=False)),
    ("bm25_only", dict(method="bm25", use_reranker=False)),
    ("hybrid (no reranker)", dict(method="hybrid", use_reranker=False)),
    ("hybrid + reranker", dict(method="hybrid", use_reranker=True)),
]


def load_queries(retr):
    if not QUERIES.exists():
        raise SystemExit(
            f"Missing {QUERIES}.\nTest cases are human-written — see eval/README.md for the format."
        )
    pcode_to_id = {r.p_code.upper(): r.id for r in retr.records.values()}
    vag_to_id = {r.vag_code: r.id for r in retr.records.values()}

    rows = []
    for line in QUERIES.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        obj = json.loads(line)
        gold = set(obj.get("gold_ids", []))
        gold |= {pcode_to_id[p.upper()] for p in obj.get("gold_pcodes", []) if p.upper() in pcode_to_id}
        gold |= {vag_to_id[v] for v in obj.get("gold_vag", []) if v in vag_to_id}
        if not gold:
            raise SystemExit(f"Query has no resolvable gold label: {obj}")
        rows.append((obj["query"], gold))

    if not rows:
        raise SystemExit(
            f"{QUERIES} contains no test cases yet. Add human-written cases (see eval/README.md)."
        )
    return rows


def score(ranked_ids, gold):
    r1 = float(any(i in gold for i in ranked_ids[:1]))
    r3 = float(any(i in gold for i in ranked_ids[:3]))
    r5 = float(any(i in gold for i in ranked_ids[:5]))
    rr = 0.0
    for rank, i in enumerate(ranked_ids, 1):
        if i in gold:
            rr = 1.0 / rank
            break
    return r1, r3, r5, rr


def run():
    retr = get_retriever()
    queries = load_queries(retr)

    table = []
    for name, kw in MODES:
        agg = [0.0, 0.0, 0.0, 0.0]
        for q, gold in queries:
            hits = retr.retrieve(q, k=5, **kw)
            for j, v in enumerate(score([h.id for h in hits], gold)):
                agg[j] += v
        n = len(queries)
        table.append((name, agg[0] / n, agg[1] / n, agg[2] / n, agg[3] / n))

    md = [
        f"# Retrieval eval — {len(queries)} human-written queries\n",
        "| mode | Recall@1 | Recall@3 | Recall@5 | MRR |",
        "|---|---|---|---|---|",
    ]
    md += [f"| {m} | {a:.3f} | {b:.3f} | {c:.3f} | {d:.3f} |" for m, a, b, c, d in table]
    out = "\n".join(md) + "\n"
    print(out)
    RESULTS.write_text(out)
    print(f"Wrote {RESULTS}")


if __name__ == "__main__":
    run()
