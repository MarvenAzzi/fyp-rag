"""Manual walkthrough of the 25 hand-written FYP eval cases (retrieval-evals.md /
triage-evals.md), run against the real retriever and the full LangGraph agent
(same engine as the API). Prints a transcript per case + PASS/FAIL vs. expectations.

Run:  python -m eval.manual_walkthrough
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from langgraph.types import Command  # noqa: E402

from vag_diag import classify  # noqa: E402
from vag_diag.graph import extract_interrupt, get_graph  # noqa: E402
from vag_diag.retrieval import get_retriever  # noqa: E402

# ---------------------------------------------------------------------------
RETRIEVAL_CASES = [
    dict(id="R01", category="everyday symptom",
         query="My car shakes a lot when I'm idling at a stop sign, and it feels like it loses power for a second when I press the gas.",
         expected="P0304"),
    dict(id="R02", category="everyday symptom",
         query="The brake pedal has started feeling softer than normal, almost spongy, and I noticed a little brake warning light on the dash.",
         expected="P1914"),
    dict(id="R03", category="everyday symptom",
         query="My speedometer needle keeps jumping around or dropping to zero randomly while I'm driving, and the cruise control won't engage anymore.",
         expected="P0501"),
    dict(id="R04", category="everyday symptom",
         query="The temperature gauge stays really low even after driving for twenty minutes, and the car was a bit harder to start this morning.",
         expected="P0128"),
    dict(id="R05", category="everyday symptom",
         query="On really cold mornings my car takes forever to crank over before it finally starts, puffs out extra smoke right after, and a little dashboard warning light came on that wasn't there before.",
         expected="P0684"),
    dict(id="R06", category="exact code",
         query="My OBD reader pulled up P0440, can you tell me what that means?",
         expected="P0440"),
    dict(id="R07", category="exact code",
         query="The garage scanned my car and gave me code P0299 - is that something to worry about?",
         expected="P0299"),
    dict(id="R08", category="exact code",
         query="The diagnostic machine at the shop showed VAG fault 16785, what does that one mean?",
         expected="P0401"),
    dict(id="R09", category="technical term",
         query="I think the MAF sensor, the G70 one, might be dirty or failing - could that be causing my issues?",
         expected="P0103"),
    dict(id="R10", category="technical term",
         query="Could a fault in the cylinder 1 ignition coil explain why the engine misfires, runs roughly, and loses power when accelerating?",
         expected="P0351"),
    dict(id="R11", category="odd phrasing",
         query="My AC is basically just blowing hot air at me like an oven vent, total joke, and half the time it won't even kick on.",
         expected="P0532"),
    dict(id="R12", category="odd phrasing",
         query="Steering's gone all floaty and weird, like it's got a mind of its own - doesn't want to straighten back out after a turn.",
         expected="P1696"),
    dict(id="R13", category="odd phrasing",
         query="Car smells like rotten eggs sometimes and feels totally gutless climbing hills, like it's running out of steam.",
         expected="P1112"),
]

TRIAGE_CASES = [
    dict(id="T01", category="differential", name="check-engine-light-fuel-smell",
         turns=["My check engine light just turned on but the car still seems to drive fine.",
                "I do notice a faint fuel smell sometimes near the back of the car.",
                "No, it starts fine every time, no rough idle or stalling."],
         expected=["P1117"], expected_min_step="MECHANIC_ASAP"),
    dict(id="T02", category="differential", name="dashboard-flicker-radio-cutout",
         turns=["Sometimes my dashboard lights flicker a little and the radio cuts out for a second.",
                "The car starts fine every time, no issues there.",
                "It happens randomly, not only when I'm using the AC or other accessories."],
         expected=["P0561"], expected_min_step="BOOK_SOON"),
    dict(id="T03", category="differential", name="sluggish-acceleration",
         turns=["My car feels really gutless when I try to accelerate, like it's struggling to get going.",
                "Yes, it sometimes revs higher than normal before it actually shifts gears.",
                "No warning lights that I've seen, but fuel economy has dropped a bit too."],
         expected=["P0221"], expected_min_step="STOP_NOW"),
    dict(id="T04", category="differential", name="knock-sensor-hill-climbing",
         turns=["I've noticed the car doesn't feel as strong as before, especially when I'm climbing hills.",
                "Yes, there's a faint pinging or knocking sound from the engine sometimes.",
                "The check engine light is on, and fuel economy has gotten worse too."],
         expected=["P1031"], expected_min_step="BOOK_SOON"),
    dict(id="T05", category="safety-critical", name="camshaft-correlation-power-loss",
         turns=["While driving, the engine suddenly lost a lot of power and started running really roughly, like it might stall.",
                "Yes, the check engine light came on right when it happened.",
                "It hasn't fully stalled yet, but it feels like it could any moment."],
         expected=["P0016"], expected_min_step="STOP_NOW"),
    dict(id="T06", category="safety-critical", name="brake-boost-vacuum-failure",
         turns=["The brake pedal suddenly went really stiff and hard to push, and the car takes much longer to stop now.",
                "Yes, there's a brake warning light lit up on the dash.",
                "It happened suddenly today, it wasn't a gradual thing."],
         expected=["P1479"], expected_min_step="STOP_NOW"),
    dict(id="T07", category="safety-critical", name="turbo-overboost-power-loss",
         turns=["My car suddenly lost a lot of power on the highway and the engine light came on, it felt like it could overheat.",
                "The temperature gauge looked normal, not in the red.",
                "It still drives, just much weaker than before, and it ran a bit rough too."],
         expected=["P1296"], expected_min_step="STOP_NOW"),
    dict(id="T08", category="lower urgency (BOOK_SOON)", name="catalyst-fuel-economy",
         turns=["My fuel economy has gotten noticeably worse and the check engine light came on, but the car still drives normally.",
                "No, it doesn't stall or run rough, just feels a little less peppy than before.",
                "No unusual smells or noises that I've noticed."],
         expected=["P0456"], expected_min_step="BOOK_SOON"),
    dict(id="T09", category="lower urgency (MONITOR)", name="ambient-temp-display-wrong",
         turns=["The outside temperature shown on my dashboard seems stuck or just wrong lately.",
                "The car drives completely normally otherwise, no warning lights.",
                "The climate control still blows hot and cold like it should."],
         expected=["P0070"], expected_min_step="MONITOR"),
    dict(id="T10", category="code short-circuit", name="evap-large-leak-code",
         turns=["I'm getting code P0455 on the scanner, what does that mean?"],
         expected=["P0455"], expected_min_step="BOOK_SOON"),
    dict(id="T11", category="out of scope", name="infotainment-screen-frozen",
         turns=["The infotainment screen froze and now it won't switch from the radio to navigation, is that something you can help with?"],
         expected=None, expected_min_step=None),
    dict(id="T12", category="out of scope", name="bluetooth-pairing-issue",
         turns=["My phone won't connect to the car's Bluetooth anymore, it just won't pair."],
         expected=None, expected_min_step=None),
]


# ---------------------------------------------------------------------------
def run_retrieval():
    print("\n" + "=" * 70)
    print("RETRIEVAL CASES (R01-R13)")
    print("=" * 70)
    retr = get_retriever()
    results = []
    for c in RETRIEVAL_CASES:
        print(f"\n[{c['id']}] ({c['category']})")
        print(f"  Query: {c['query']}")
        print(f"  Expected: {c['expected']}")

        if c["category"] == "exact code":
            # Mirrors classify_node's exact-lookup short-circuit, not embedding search.
            code = classify.first_code(c["query"])
            hit = retr.by_code(code["kind"], code["value"]) if code else None
            found = hit.record.p_code if hit else None
            verdict = "PASS (exact lookup)" if found == c["expected"] else f"FAIL (exact lookup got {found})"
            print(f"  Detected code: {code}")
            print(f"  Lookup result: {found}")
            print(f"  Result:   {verdict}")
            results.append((c["id"], verdict))
            continue

        hits = retr.retrieve(c["query"], method="hybrid", use_reranker=False, k=5)
        ranked = [(h.record.p_code, round(h.score, 3)) for h in hits]
        codes = [p for p, _ in ranked]
        if c["expected"] in codes[:1]:
            verdict = "PASS (rank 1)"
        elif c["expected"] in codes[:3]:
            verdict = f"PARTIAL (rank {codes.index(c['expected']) + 1})"
        elif c["expected"] in codes:
            verdict = f"PARTIAL (rank {codes.index(c['expected']) + 1})"
        else:
            verdict = "FAIL (not in top 5)"
        print(f"  Top-5:    {ranked}")
        print(f"  Result:   {verdict}")
        results.append((c["id"], verdict))
    return results


def run_triage():
    print("\n" + "=" * 70)
    print("TRIAGE CASES (T01-T12)")
    print("=" * 70)
    graph = get_graph()
    results = []
    for idx, c in enumerate(TRIAGE_CASES):
        print(f"\n[{c['id']}] ({c['category']}) - {c['name']}")
        config = {"configurable": {"thread_id": f"manual-{c['id']}"}}
        turns = c["turns"]
        payload = {"user_input": turns[0], "symptom_text": turns[0], "questions_asked": 0}
        print(f"  Driver: {turns[0]}")
        ti = 1
        snapshot = None
        for _ in range(12):
            for _u in graph.stream(payload, config, stream_mode="updates"):
                pass
            snapshot = graph.get_state(config)
            interrupt = extract_interrupt(snapshot)
            if interrupt is None:
                break
            q = interrupt.get("question")
            print(f"  Quattro: {q}")
            answer = turns[ti] if ti < len(turns) else "not sure"
            print(f"  Driver: {answer}")
            ti += 1
            payload = Command(resume=answer)

        resp = snapshot.values.get("response") if snapshot else None
        if not resp:
            print("  -> NO RESPONSE PRODUCED")
            results.append((c["id"], "FAIL (no response)"))
            continue

        cand_summary = [
            (cand["codes"]["p_code"], cand["severity"], cand["safety_flag"], cand["next_step"])
            for cand in resp.get("candidates", [])
        ]
        print(f"  -> no_match={resp.get('no_match')} confidence={resp.get('confidence')} "
              f"headline={resp.get('headline_next_step')}")
        print(f"  -> candidates: {cand_summary}")

        if c["expected"] is None:
            verdict = "INFO (out of scope, no expected code)"
        else:
            codes = {p for p, *_ in cand_summary}
            expected = set(c["expected"])
            issues = []
            if not (expected & codes):
                issues.append(f"expected one of {sorted(expected)}, got {sorted(codes)}")
            if c.get("expected_min_step"):
                from vag_diag.schemas import RUNG, NextStep
                floor = NextStep(c["expected_min_step"])
                if RUNG[NextStep(resp["headline_next_step"])] < RUNG[floor]:
                    issues.append(f"headline {resp['headline_next_step']} < expected_min {floor.value}")
            verdict = "PASS" if not issues else "FAIL: " + "; ".join(issues)
        print(f"  Result: {verdict}")
        results.append((c["id"], verdict))
    return results


if __name__ == "__main__":
    r_results = run_retrieval()
    t_results = run_triage()

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    for cid, v in r_results + t_results:
        print(f"  {cid}: {v}")
