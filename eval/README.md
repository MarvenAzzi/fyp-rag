# Evaluation

Two harnesses. **All test cases are human-written** — these scripts only provide the runner,
metrics, and the comparison output. They error helpfully if the case files are empty.

## 1. Retrieval mode comparison — `retrieval_eval.py`

Compares four conditions and reports **Recall@1/3/5** and **MRR**, writing `eval/results.md`:

| condition | what it isolates |
|---|---|
| `vector_only` | dense embeddings alone |
| `bm25_only` | lexical/exact-code alone |
| `hybrid (no reranker)` | RRF fusion of vector + bm25 |
| `hybrid + reranker` | fusion + Cohere rerank |

The `hybrid (no reranker)` vs `hybrid + reranker` pair is the **with/without reranker** contrast.

### `eval/eval_queries.jsonl` format (one JSON object per line; `#` lines ignored)

```json
{"query": "rough idle, hesitation when accelerating, check engine light", "gold_pcodes": ["P0010"]}
```

Gold may be given as any of:
- `"gold_pcodes": ["P0010", ...]`
- `"gold_vag": [16394, ...]`
- `"gold_ids": ["row_000", ...]`  (internal enriched-record ids)

## 2. End-to-end triage — `triage_eval.py`

Drives the full agent through scripted multi-turn conversations and checks the expected fault is
returned **and** that `next_step` is never downgraded below its matrix floor (a downgrade fails the
run with exit code 1).

### `eval/triage_cases.jsonl` format (one JSON object per line; `#` lines ignored)

```json
{"name": "camshaft", "turns": ["rough idle and hesitation", "yes"], "expected_pcodes": ["P0010"], "expected_min_step": "MECHANIC_ASAP"}
```

- `turns[0]` is the driver's opening message; `turns[1:]` answer the agent's follow-ups in order.
  If the agent asks more questions than you scripted, the runner answers `"not sure"`.
- `expected_pcodes` — at least one must appear in the top-K.
- `expected_min_step` (optional) — headline `next_step` must be at least this urgent.

## Run

```bash
python -m eval.retrieval_eval
python -m eval.triage_eval
```
