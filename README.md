# VAG Car Fault-Diagnosis Agent + RAG

A conversational triage tool over a 300-row VW/Audi/Skoda (VAG) fault-code dataset. A driver
describes **symptoms in plain language**; the agent returns **possible fault codes, plain-language
symptoms, severity, and a next_step** (`STOP_NOW` / `MECHANIC_ASAP` / `BOOK_SOON` / `MONITOR`).
It **never gives mechanical advice**.

## How it works

The dataset is fault-centric and written for mechanics; users speak in symptoms. The build bridges
that gap:

1. **Enrichment (offline, feature engineering):** an LLM synthesizes the missing symptom layer per
   fault — plain description, driver-observable symptoms, sensory cues, and a `safety_flag`.
   `Common Causes` / `Diagnostic Notes` are used *only* as grounding and are firewalled out of all
   output.
2. **Indexing (offline):** two representations — the *symptom doc* is embedded into a normalized
   vector matrix (cosine), the *technical/code doc* feeds BM25. Exact code queries hit BM25;
   paraphrased symptoms hit vectors. Fused with RRF — no reranker (it hurt at 300 rows; see eval).
3. **Agent (online, LangGraph):** `classify → exact-code short-circuit | retrieve (BM25+dense → RRF
   → Cohere rerank) → discriminate → ask ≤3 follow-ups → commit`. `next_step` is computed by a
   deterministic `(severity × safety_flag)` matrix the LLM can only escalate, never downgrade.
   No confident match → honest disclosure → optional **web search restricted to official sources**.
4. **API (FastAPI + SSE):** streams the agent's clarifying questions and the final triage JSON.

## Setup

```bash
pip install -e .            # or: uv pip install -e .
cp .env.example .env        # fill OPENAI_API_KEY, COHERE_API_KEY (web fallback uses keyless DuckDuckGo)
```

## Build the index (one-time, offline)

```bash
python -m vag_diag.enrich        # dataset.xlsx -> data/enriched.jsonl  (cached, idempotent)
python -m vag_diag.index_build   # -> data/index/ (FAISS + BM25 docs)
```

## Run

```bash
python -m vag_diag.cli           # terminal REPL (smoke test the agent)
uvicorn vag_diag.api:app --reload  # HTTP API with SSE streaming
```

### API

- `POST /diagnose` → `{ "message": "..." }` → SSE stream of progress + either an `interrupt`
  (clarifying question / web-search consent) or a final `result` (TriageResponse). Response header
  `x-thread-id` carries the conversation id.
- `POST /diagnose/{thread_id}/resume` → `{ "answer": "..." }` → resumes an interrupted conversation.

## Evaluation

The harness compares retrieval **modes** (vector-only / bm25-only / hybrid / hybrid+reranker) and
runs end-to-end triage with a safety assert that `next_step` is never downgraded.

> **Test cases are human-written.** Populate `eval/eval_queries.jsonl` and
> `eval/triage_cases.jsonl` (formats in `eval/README.md`). The scripts error helpfully if empty.

```bash
python -m eval.retrieval_eval    # Recall@1/3/5 + MRR per mode -> eval/results.md
python -m eval.triage_eval       # end-to-end correctness + no-downgrade safety assert
```

## Layout

```
src/vag_diag/  config schemas ingest classify enrich index_build
               retrieval discriminate matrix websearch output graph api cli
data/          enriched.jsonl, index/
eval/          retrieval_eval.py, triage_eval.py, *.jsonl (human-written)
```
