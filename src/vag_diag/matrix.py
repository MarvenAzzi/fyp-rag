"""Deterministic next_step derivation. The LLM may ESCALATE a rung but never downgrade —
this is enforced structurally here, not by trusting the model."""
from __future__ import annotations

from typing import Iterable, Optional

from .schemas import NextStep, RUNG, RUNG_TO_STEP, SafetyFlag, Severity


def base_next_step(severity: Severity, safety_flag: SafetyFlag) -> NextStep:
    """The (severity × safety_flag) matrix floor."""
    if safety_flag == SafetyFlag.unsafe:
        return NextStep.stop_now
    if severity == Severity.critical:
        return NextStep.mechanic_asap
    if severity == Severity.warning:
        return NextStep.book_soon
    return NextStep.monitor


def clamp_escalation(base: NextStep, llm_suggestion: Optional[NextStep]) -> NextStep:
    """Allow the LLM to raise urgency; clamp any attempt to lower it below the matrix floor."""
    base_r = RUNG[base]
    if llm_suggestion is None:
        return base
    final_r = max(base_r, min(RUNG[llm_suggestion], 4))
    return RUNG_TO_STEP[final_r]


def headline(steps: Iterable[NextStep]) -> NextStep:
    """Most urgent rung across candidates — err toward caution."""
    rungs = [RUNG[s] for s in steps]
    return RUNG_TO_STEP[max(rungs)] if rungs else NextStep.monitor


def at_least(step: NextStep, floor: NextStep) -> NextStep:
    """Conservative floor (used to hedge web-sourced answers)."""
    return RUNG_TO_STEP[max(RUNG[step], RUNG[floor])]
