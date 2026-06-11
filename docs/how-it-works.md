# How This Project Works — A Beginner's Guide

*For someone who has never touched RAG, embeddings, or AI agents. Simple words first, the
technical term right after — so by the end you'll know both what this does and what the jargon
means.*

---

## 1. What is this?

Think of a **triage nurse** at a hospital. You walk in and describe what hurts. The nurse doesn't
operate on you — they listen, ask two or three sharp questions, and tell you: *"this is probably X
or Y, it's urgent / it can wait, go see the specialist."*

This project is a triage nurse **for VW / Audi / Škoda cars**.

You type, in plain language: *"When I stop at a red light, the car starts vibrating."* The system
asks a couple of clarifying questions, then answers with:

- **Possible fault codes** — the official diagnostic codes a mechanic's scanner would show
  (like `P0305`), ranked from most to least likely
- **Severity** — how bad each one is (Critical / Warning / Info)
- **A next step** — exactly one of: `STOP_NOW` · `MECHANIC_ASAP` · `BOOK_SOON` · `MONITOR`

And one deliberate limitation: **it never tells you how to fix anything.** No "replace your
spark plugs." It's an information tool, not a repair manual — the same way the nurse doesn't hand
you a scalpel.

The project has two halves:

```mermaid
flowchart LR
    UI["Chat app — the face<br/>rag-demo/ · Next.js"] <-->|"HTTP + live streaming"| BE["Python backend — the brain<br/>src/vag_diag/ · FastAPI"]
```

---

## 2. The data we have — and the problem with it

Everything starts from one Excel file: `dataset.xlsx`, **300 rows** of VAG fault codes. One real
row looks like this:

| Column | Value |
|---|---|
| VAG Code | 16394 |
| P-Code | P0010 |
| Description | *Bank 1: Camshaft A (Intake) Position Actuator Malfunction (N205)* |
| Severity | Critical |
| Common Causes | Camshaft Adjustment Valve 1 (N205) faulty, Wiring/Connectors |
| Diagnostic Notes | Check oil pressure and N205 resistance. |

Spot the problem? **This data speaks mechanic.** A driver doesn't say "my camshaft position
actuator is malfunctioning" — they say *"my car shakes at a red light."* Those two sentences share
basically zero words, even though they describe the same fault.

If you naively searched this table with a driver's sentence, you'd find nothing useful. The whole
project is built to bridge that gap, in three moves:

1. **Translate** the mechanic data into driver language (once, offline)
2. **Search** it intelligently when a driver describes symptoms
3. **Converse** — ask questions like a nurse until the list narrows down

---

## 3. Step 1 — Teach the data to speak human

> **What's an LLM?** A Large Language Model (like GPT-4o, the model behind ChatGPT) is a program
> that reads and writes text. You give it instructions plus some input text, it produces output
> text. That's the whole interface.

Here's the project's key idea: the dataset has no "symptoms" column — **so we manufactured one.**

The script `src/vag_diag/enrich.py` runs every one of the 300 rows through GPT-4o **once**, with
instructions like: *"You're given a technical fault definition. Write the symptoms a DRIVER would
actually notice — plain words, no jargon, don't invent anything this fault wouldn't cause."*

Before and after, for the fault "Idle System Learned Value: Upper Limit Reached":

| | |
|---|---|
| **Before** (dataset) | *Idle System Learned Value: Upper Limit Reached* |
| **After** (generated) | *"The engine may shake or vibrate more than usual at idle" · "The idle speed may fluctuate up and down while stopped" · "The engine might stall when coming to a stop"* |

Now *"car vibrates at a red light"* has something it can actually match against.

This step is called **feature engineering** — reshaping raw data so the search step can succeed.
It also generates a `safety_flag` per fault (*is this car safe to drive?*), which Step 4 uses.

Three guardrails keep the LLM honest: it only sees that one row (so it can't drift), symptoms are
capped at 5, and when unsure about safety it must err on the cautious side. Results are saved to
`data/enriched.jsonl` and cached — the whole pass costs about **$1.50, once**.

---

## 4. Step 2 — Make it searchable

Now we have 300 fault descriptions in driver language. How do we find the right ones when a driver
types a sentence we've never seen before? Two different search engines, used together.

> **What's an embedding?** A way to turn a sentence into a list of numbers — think of it as
> **coordinates on a map of meaning**. Sentences that mean similar things land close together on
> that map, *even if they share no words*. "Car shakes at a red light" and "engine vibrates at
> idle" end up as neighbors.

**Search engine #1 — vector search** (`data/index/vectors.npy`): every fault's symptom text gets
its coordinates computed once (using OpenAI's `text-embedding-3-small`). At question time, the
driver's sentence gets coordinates too, and we measure closeness with **cosine similarity** — a
score from 0 to 1. On this dataset, measured: real matches score **~0.5–0.7**, unrelated nonsense
("my bluetooth won't pair") scores **~0.25–0.30**. That gap matters — below **0.35** the system
says *"I don't know this one"* instead of guessing.

**Search engine #2 — BM25** — basically **Ctrl+F with a ranking brain**. It matches exact words,
which embeddings are surprisingly bad at. If a driver types `P0011` or mentions `N205`, BM25 nails
it instantly.

**Combining them** (`src/vag_diag/retrieval.py`): run both, then merge the two ranked lists with a
simple recipe called **RRF** (reciprocal rank fusion — items ranked high by either list rise to
the top). This combo is called **hybrid search**.

> **So what's RAG?** *Retrieval-Augmented Generation.* Instead of letting the AI answer from
> memory (where it can make things up — called **hallucination**), you first **retrieve** real
> documents and force the AI to work from those. An open-book exam instead of a closed-book one.
> Every fault code this system shows you exists in the dataset — the AI cannot invent one.

---

## 5. Step 3 — The agent (the part that asks questions)

A normal AI app is one-shot: question in, answer out. This project is an **agent** — meaning the
program can **decide, ask, loop, and use tools** before answering. Built with **LangGraph**, a
library for writing such flows as an explicit map of states:

```mermaid
flowchart TD
    M(["Your message"]) --> C{"Did you type a code<br/>like P0305?"}
    C -->|"yes"| L["Look it up directly"]
    C -->|"no — just symptoms"| R["Hybrid search<br/>finds ~10 candidate faults"]
    R --> D{"Confident enough<br/>to answer?"}
    D -->|"still ambiguous"| Q["Ask ONE smart question<br/>(max 3 in total)"]
    Q -->|"your answer narrows the list"| D
    D -->|"nothing matched well"| H["Say so honestly"]
    H --> W{"Want me to<br/>search the web?"}
    W -->|"yes"| S["Search official VW / Audi / Škoda<br/>sources only — answers carry links"]
    W -->|"no"| F
    D -->|"yes — or 3 questions used"| F["Final answer:<br/>ranked codes + severity + next step"]
    L --> F
    S --> F
```

Watch it on the real conversation:

> **You:** When I stop at a red light, the car starts vibrating.
>
> *(Search returns a tight cluster: an idle-control fault and three cylinder-misfire faults — all
> plausible, too close to call.)*
>
> **Agent:** Does the engine light come on when the car vibrates?
> **You:** yes, it flashes
>
> *(A flashing engine light is a classic misfire sign — the misfires jump above the idle fault.)*

The clever part: a small, cheap model (`gpt-4o-mini`) looks at the candidates and picks the **one
question that best separates them** — like a doctor asking "does it hurt when you breathe in?"
precisely because pneumonia and a pulled muscle answer that differently. Each answer **re-ranks
and filters** the candidate list (`src/vag_diag/discriminate.py`). Hard cap: **3 questions**, then
it must answer with its best ranking.

The **web search** branch is the agent's only "tool": if the dataset has no good match *and you
say yes*, it searches the web — but results are filtered in code against a whitelist of official
sources, and anything web-sourced comes back marked as such, with links (`websearch.py`).

---

## 6. Step 4 — Safety rails (what the AI is *not* allowed to decide)

The most important design decision in the project: **urgency is computed by plain code, not by the
AI.** A fixed table in `src/vag_diag/matrix.py`:

| Fault's safety flag | Severity | → Next step |
|---|---|---|
| unsafe_to_drive | *(any)* | **STOP_NOW** |
| drivable with caution | Critical | **MECHANIC_ASAP** |
| drivable with caution | Warning | **BOOK_SOON** |
| cosmetic / Info | Info | **MONITOR** |

On top of that, three structural guarantees:

- **The no-downgrade clamp.** The AI may *raise* urgency (you mention smoke → escalate). It is
  mathematically prevented from *lowering* it — the code takes `max(table_value, AI_value)`.
  A reassuring-but-wrong AI cannot tell you a dangerous car is fine.
- **The output firewall.** The dataset's mechanic-only columns (Common Causes, Diagnostic Notes —
  i.e., repair advice) are used internally for matching but are **absent from the response data
  structure itself** (`output.py`). They can't leak, no matter what the AI does.
- **Honest unknowns.** Below the 0.35 relevance floor the system says it doesn't know, rather
  than serving its least-bad guess as if it were confident.

---

## 7. Step 5 — The chat app

The frontend (`rag-demo/`, Next.js + Tailwind, Apple-style design) is a thin face over the brain.
Two things in it are worth understanding:

- **Streaming (SSE).** The backend doesn't reply in one block — it streams **events** over a
  held-open connection (*Server-Sent Events*): "progress" events drive the typing indicator,
  then either a question or the final result arrives. That's why it feels live, like ChatGPT.
- **Pause and resume.** When the agent asks you a question, the backend has literally **paused
  mid-run** (an *interrupt*), saving its place under a conversation ID. Your reply *resumes* that
  exact run (`hooks/use-diagnose.ts`, `lib/api.ts`). The chat isn't simulating a dialogue — the
  program is genuinely waiting for you.

The final answer renders as cards: each fault code with colored severity and next-step badges
(red/orange/yellow/green), expandable symptoms, and source links when the web was used.

---

## 8. How do we know it works?

Three honest checks live in `eval/`:

1. **Human-written test cases.** Real symptom phrasings with the known correct fault code. They're
   written by people, never auto-generated — otherwise the system would be grading itself with
   questions it wrote.
2. **Search-mode comparison.** The harness runs every test query through vector-only, BM25-only,
   hybrid, and hybrid + a "reranker", and scores each (did the right code appear in the top 5?).
   This is how design decisions get made by **measurement, not taste**. True story: this project
   originally used a paid reranking model. Measurement showed the *same correct match* scored
   0.003 or 0.979 depending only on phrasing — so unstable it broke the "I don't know" detection.
   We removed it. The system got simpler *and* better.
3. **The safety test.** An automated check asserts the next-step urgency was never downgraded
   below the table in Step 4. If it ever is, the test run fails outright.

---

## 9. Try it yourself

```bash
# Backend (Python 3.12, from the project root)
source .venv/bin/activate
pip install -e .
cp .env.example .env            # add your OPENAI_API_KEY
python -m vag_diag.enrich       # one-time, ~$1.50 (cached after that)
python -m vag_diag.index_build  # build the search index
uvicorn vag_diag.api:app        # the brain, on http://localhost:8000

# Frontend (second terminal)
cd rag-demo
npm install
npm run dev                     # the face, on http://localhost:3000
```

Or skip the browser and chat in the terminal: `python -m vag_diag.cli`

---

## 10. FAQ

**Does it learn from my conversations?** No. Nothing you type changes the system. The only
"learning" happened once, offline, in Step 1.

**Why only VW / Audi / Škoda?** That's what the 300-row dataset covers. The generic `P` codes
overlap with other brands, but the VAG codes and severity data don't transfer.

**Why won't it tell me how to fix the car?** By design. Repair guidance from an AI to a
non-mechanic is a safety liability — so the repair-related data is firewalled out (Step 6).

**Can it be wrong?** Yes — that's why it returns a *ranked list* with a confidence level instead
of one confident answer, and why urgency always errs upward, never downward.

**Why "Alpha"?** Small dataset (300 faults, with some duplicate rows), AI-generated symptom
descriptions that deserve more human review, and a web fallback that's still being tuned.

---

## 11. Glossary

| Term | Plain meaning |
|---|---|
| **LLM** | A model that reads and writes text (GPT-4o here). |
| **Prompt** | The instructions + input text you give an LLM. |
| **Hallucination** | An LLM confidently making something up. RAG exists to prevent this. |
| **Embedding** | A sentence turned into coordinates on a "map of meaning". |
| **Vector search** | Finding the nearest neighbors on that map. |
| **Cosine similarity** | The 0–1 closeness score between two embeddings. |
| **BM25** | Keyword search with smart ranking — exact words, like codes. |
| **Hybrid search** | Vector search + BM25 together. |
| **RRF** | The recipe that merges the two ranked lists into one. |
| **RAG** | Retrieve real documents first, then let the AI answer from them. Open-book exam. |
| **Agent** | An AI program that can decide, ask, loop, and use tools — not just answer once. |
| **State machine** | The explicit map of steps the agent moves through (`graph.py`). |
| **Interrupt / resume** | The agent pausing mid-run to ask you something, then continuing. |
| **SSE** | Server-Sent Events — how answers stream in live over one connection. |
| **Feature engineering** | Reshaping raw data (here: generating the symptom column) so search works. |
| **Eval** | Measured tests that prove the system works — and catch it when it doesn't. |
