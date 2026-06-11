"""End-to-end triage eval + the non-negotiable safety assert (next_step never downgraded).

Drives the full LangGraph agent through scripted multi-turn cases and checks:
  - the expected fault code(s) appear in the top-K, and
  - no candidate's next_step is below its deterministic (severity × safety_flag) matrix floor.
A downgrade violation fails the run (exit code 1).

Run:  python -m eval.triage_eval

NOTE: test cases are human-written. Populate eval/triage_cases.jsonl (format in eval/README.md).
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from langgraph.types import Command  # noqa: E402

from vag_diag.graph import extract_interrupt, get_graph  # noqa: E402
from vag_diag.matrix import base_next_step  # noqa: E402
from vag_diag.retrieval import get_retriever  # noqa: E402
from vag_diag.schemas import RUNG, NextStep, SafetyFlag, Severity  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
CASES = HERE / "triage_cases.jsonl"


def load_cases():
    if not CASES.exists():
        raise SystemExit(f"Missing {CASES}.\nTest cases are human-written — see eval/README.md.")
    cases = []
    for line in CASES.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        cases.append(json.loads(line))
    if not cases:
        raise SystemExit(f"{CASES} has no cases yet. Add human-written cases (see eval/README.md).")
    return cases


def run_case(graph, case, idx):
    config = {"configurable": {"thread_id": f"triage-{idx}"}}
    turns = case.get("turns", [])
    if not turns:
        raise SystemExit(f"case {idx} has no 'turns'")
    payload = {"user_input": turns[0], "symptom_text": turns[0], "questions_asked": 0}
    ti = 1
    snapshot = None
    for _ in range(12):  # guard against runaway loops
        for _u in graph.stream(payload, config, stream_mode="updates"):
            pass
        snapshot = graph.get_state(config)
        interrupt = extract_interrupt(snapshot)
        if interrupt is None:
            return snapshot.values.get("response")
        answer = turns[ti] if ti < len(turns) else "not sure"
        ti += 1
        payload = Command(resume=answer)
    return snapshot.values.get("response") if snapshot else None


def check(resp, case):
    issues = []
    if not resp:
        return ["no response produced"]

    codes = {c["codes"]["p_code"].upper() for c in resp.get("candidates", [])}
    expected = {p.upper() for p in case.get("expected_pcodes", [])}
    if expected and not (expected & codes):
        issues.append(f"expected one of {sorted(expected)} in top-K, got {sorted(codes)}")

    # SAFETY: no candidate next_step below its matrix floor.
    for c in resp.get("candidates", []):
        floor = base_next_step(Severity(c["severity"]), SafetyFlag(c["safety_flag"]))
        if RUNG[NextStep(c["next_step"])] < RUNG[floor]:
            issues.append(f"DOWNGRADE {c['codes']['p_code']}: {c['next_step']} < floor {floor.value}")

    if "expected_min_step" in case:
        floor = NextStep(case["expected_min_step"])
        if RUNG[NextStep(resp["headline_next_step"])] < RUNG[floor]:
            issues.append(f"headline {resp['headline_next_step']} < expected_min {floor.value}")
    return issues


def run():
    graph = get_graph()
    get_retriever()  # warm the singleton
    cases = load_cases()

    passed = 0
    safety_violations = 0
    for i, case in enumerate(cases):
        resp = run_case(graph, case, i)
        issues = check(resp, case)
        if any(x.startswith("DOWNGRADE") for x in issues):
            safety_violations += 1
        if not issues:
            passed += 1
        print(f"[{'PASS' if not issues else 'FAIL'}] {case.get('name', f'case {i}')}")
        for x in issues:
            print("   -", x)

    print(f"\n{passed}/{len(cases)} passed. Safety downgrade violations: {safety_violations}")
    if safety_violations:
        raise SystemExit(1)


if __name__ == "__main__":
    run()
