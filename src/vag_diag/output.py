"""Assemble the TriageResponse. This is the output firewall: candidates are built only from
whitelisted fields, so internal_causes / internal_notes structurally cannot appear."""
from __future__ import annotations

from typing import List, Optional

from .config import TOP_K
from .matrix import base_next_step, clamp_escalation, headline
from .retrieval import Hit
from .schemas import RUNG, Candidate, Codes, NextStep, TriageResponse


def _dedupe_by_code(hits: List[Hit]) -> List[Hit]:
    """Collapse duplicate P-codes (the dataset has repeated rows). Keep the most-urgent variant —
    safety-first — while preserving first-seen order."""
    most_urgent: dict = {}
    for h in hits:
        pc = h.record.p_code.upper()
        rung = RUNG[base_next_step(h.record.severity, h.record.safety_flag)]
        if pc not in most_urgent or rung > most_urgent[pc][0]:
            most_urgent[pc] = (rung, h)
    seen, ordered = set(), []
    for h in hits:
        pc = h.record.p_code.upper()
        if pc not in seen:
            seen.add(pc)
            ordered.append(most_urgent[pc][1])
    return ordered


def _candidate(rank: int, hit: Hit, llm_escalation: Optional[NextStep] = None) -> Candidate:
    r = hit.record
    step = clamp_escalation(base_next_step(r.severity, r.safety_flag), llm_escalation)
    return Candidate(
        rank=rank,
        codes=Codes(vag=r.vag_code, p_code=r.p_code),
        plain_summary=r.plain_description,
        symptoms=r.symptoms,
        severity=r.severity,
        safety_flag=r.safety_flag,
        next_step=step,
        score=hit.score,
    )


def build_response(
    hits: List[Hit],
    questions_asked: int = 0,
    confidence: str = "medium",
    source: str = "dataset",
) -> TriageResponse:
    hits = _dedupe_by_code(hits)[:TOP_K]
    candidates = [_candidate(i, h) for i, h in enumerate(hits, start=1)]
    # Headline tracks the MOST LIKELY faults (top 2), not the scariest low-ranked outlier — still
    # caution-biased (a strong runner-up can escalate) without letting an unlikely #4 shout STOP_NOW.
    steps = [c.next_step for c in candidates[:2]]
    return TriageResponse(
        source=source,
        headline_next_step=headline(steps),
        confidence=confidence,
        questions_asked=questions_asked,
        no_match=not candidates,
        candidates=candidates,
    )


def no_match_response(questions_asked: int = 0) -> TriageResponse:
    return TriageResponse(
        source="dataset",
        headline_next_step=NextStep.book_soon,  # cautious default when we can't identify the fault
        confidence="low",
        questions_asked=questions_asked,
        no_match=True,
        candidates=[],
    )
