# Evaluation Template — copy, paste, change the words

**How to use this file:**
1. Find the block that matches what you want to write (see the labels like `Category: everyday symptom`).
2. **Copy the whole block**, paste it into your file, and **change the text after each `:`** to your own.
3. **Keep the labels** (`ID:`, `Category:`, `Query:`, …) exactly as they are. Only change what comes after them.

Every block below is a **real, finished example** — yours should look exactly the same, just with your own words.
You don't need to read the JSON section at the very bottom; that's for whoever processes your file afterward.

> Need to know how many of each to write (13 retrieval + 12 triage = 25)? See `how-to-write-evaluations.md`.

**Urgency words (use these exactly):** `MONITOR` (minor) · `BOOK_SOON` · `MECHANIC_ASAP` · `STOP_NOW` (most urgent)
**Codes** come from `dataset.xlsx` — the *P-Code* (like `P0010`) or *VAG Code* (like `16394`) of the fault you mean.

---

# Part 1 — Retrieval blocks  *(you describe symptoms; it must find the right code)*

### everyday symptom — copy this, change the words

```
ID: R01
Category: everyday symptom
Query: When I stop at a red light, the car shakes and the idle feels rough.
Correct code: P1508
```

### exact code — the driver pastes a code

```
ID: R06
Category: exact code
Query: My scanner is showing P0011, what is it?
Correct code: P0011
```

### technical term — mentions a part or sensor by name

```
ID: R09
Category: technical term
Query: I think the N205 camshaft valve is acting up.
Correct code: P0010
```

### odd phrasing — a normal fault said in slangy words

```
ID: R11
Category: odd phrasing
Query: The engine keeps hiccuping and stumbling like it's skipping a beat.
Correct code: P0305
```

> You can list more than one code if two faults genuinely fit: `Correct code: P0010, P0011`.

---

# Part 2 — Triage blocks  *(you play the driver in a short conversation)*

**`Driver says:`** is your opening line. The system may then ask 1–3 questions — each **`Then I answer:`** line is your
reply to its next question, in order. If it asks more than you wrote, that's fine, it fills the rest with "not sure".

### safety-critical — copy this, change the words

```
ID: T05
Category: safety-critical
Name: camshaft-timing
Driver says: The engine warning light came on, the car lost power and feels really rough.
Then I answer: The warning light is steady, not flashing.
Then I answer: No smoke and no weird smells.
Correct code: P0010, P0011
At least this urgent: MECHANIC_ASAP
```

### differential — vague start, it should ask before answering

```
ID: T01
Category: differential
Name: vibration-at-idle
Driver says: When I stop at a red light my car starts vibrating.
Then I answer: No, the warning light is off.
Then I answer: It only happens when I'm stopped, never while driving.
Correct code: P1508
At least this urgent: BOOK_SOON
```

### lower urgency — should come back BOOK_SOON

```
ID: T08
Category: lower urgency
Name: air-temp-sensor
Driver says: My fuel economy got a bit worse and the engine light is on, but it drives fine.
Then I answer: No, it doesn't stall or shake.
Correct code: P0112
At least this urgent: BOOK_SOON
```

### lower urgency — should come back MONITOR (minor)

```
ID: T09
Category: lower urgency
Name: ac-not-cold
Driver says: My air conditioning isn't getting as cold as it used to.
Then I answer: The car drives totally normally otherwise.
Correct code: P0532
At least this urgent: MONITOR
```

### code short-circuit — opener already has a code, expect an instant answer

```
ID: T10
Category: code short-circuit
Name: coolant-code
Driver says: I'm getting code P0116, what does it mean?
Correct code: P0116
At least this urgent: BOOK_SOON
```

### out-of-scope — not an engine fault; expect an honest "I don't know"

```
ID: T11
Category: out-of-scope
Name: bluetooth
Driver says: My Bluetooth won't connect to the car stereo.
Correct code: (leave empty — this is not an engine fault)
At least this urgent: (leave empty)
Expected: the system should say it can't help / doesn't know — it must NOT invent a fault code.
```

---

## (For processing later — you can ignore this)

How each label becomes JSON for the test runner:

**Retrieval block → `eval/eval_queries.jsonl`**
`Query` → `query` · `Correct code` → `gold_pcodes`
→ `{"query": "When I stop at a red light...", "gold_pcodes": ["P1508"]}`

**Triage block → `eval/triage_cases.jsonl`**
`Name` → `name` · `Driver says` + each `Then I answer` (in order) → `turns` · `Correct code` → `expected_pcodes` · `At least this urgent` → `expected_min_step`
→ `{"name": "camshaft-timing", "turns": ["The engine warning light came on...", "The warning light is steady...", "No smoke and no weird smells."], "expected_pcodes": ["P0010","P0011"], "expected_min_step": "MECHANIC_ASAP"}`
