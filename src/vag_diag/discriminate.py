"""Differential-diagnosis step.

A cheap LLM looks at the conversation so far + the candidate faults and decides ONE of:
  - ask  : a single short yes/no question about a symptom the driver has NOT mentioned, that
           meaningfully narrows the candidates (never repeats an earlier question);
  - commit: the description already points to a fault / small set;
  - none : none of the candidates plausibly match.

It also returns the still-plausible codes, so a "yes/no" answer actually FILTERS the working set
instead of just being concatenated onto the query. The cosine no-match gate and the deterministic
next_step matrix live elsewhere and are not delegated to the model.
"""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from .config import DISCRIMINATE_MODEL, NO_MATCH_THRESHOLD, TOP_K
from .retrieval import Hit


class TriageStep(BaseModel):
    decision: Literal["ask", "commit", "none"]
    question: Optional[str] = Field(
        default=None, description="Plain-language yes/no question; required when decision=='ask'."
    )
    plausible_pcodes: List[str] = Field(
        default_factory=list, description="Subset of candidate P-codes still consistent, most likely first."
    )


_PROMPT = """You are triaging a car fault for a VW/Audi/Skoda driver. Do NOT give repair or mechanical advice.

Driver's description so far:
{symptom_text}

Candidate faults (P-code: plain description | typical symptoms):
{candidates}

Questions already asked (NEVER repeat or merely rephrase these):
{asked}

Choose ONE:
- "ask": PREFER this when the driver's description is brief or vague AND the candidates include
  meaningfully different faults (e.g. an idle/air-control issue vs a cylinder misfire vs a fuel/lean
  problem). Ask ONE short yes/no question about an observable the driver has NOT mentioned that best
  separates the candidates — e.g. dashboard warning light steady vs flashing, whether it happens only
  at idle/stopped or also while driving, any unusual smell or sound. Put it in `question` (plain
  language, no part numbers/jargon) and list the still-plausible codes in `plausible_pcodes`.
- "commit": when the candidates are essentially the same underlying fault, or the driver has already
  given enough detail to rank them. List them in `plausible_pcodes`, most likely first.
- "none": if none of the candidates plausibly match the description.

In `plausible_pcodes`, include ONLY codes consistent with the driver's answers so far — drop any the
answers rule out, and order them best-first.
Ask at most one question per turn; never repeat an earlier question. Only use P-codes from the list."""


def cosine_no_match(hits: List[Hit]) -> bool:
    """True when even the best candidate is below the calibrated relevance floor."""
    return (not hits) or max(h.score for h in hits) < NO_MATCH_THRESHOLD


def llm_step(symptom_text: str, hits: List[Hit], asked: List[str], force_commit: bool = False) -> TriageStep:
    from langchain_openai import ChatOpenAI

    candidates = "\n".join(
        f"- {h.record.p_code}: {h.record.plain_description} | symptoms: {', '.join(h.record.symptoms)}"
        for h in hits
    )
    prompt = _PROMPT.format(
        symptom_text=symptom_text,
        candidates=candidates,
        asked="; ".join(asked) if asked else "(none yet)",
    )
    if force_commit:
        prompt += (
            "\n\nYou have asked enough questions already. You MUST choose 'commit' (or 'none') now — "
            "do NOT ask. Rank plausible_pcodes best-first using everything the driver has said."
        )
    llm = ChatOpenAI(model=DISCRIMINATE_MODEL, temperature=0).with_structured_output(TriageStep)
    try:
        step = llm.invoke(prompt)
    except Exception:
        # On any failure, fall back to committing the current set — never get stuck asking.
        return TriageStep(decision="commit", plausible_pcodes=[h.record.p_code for h in hits[:TOP_K]])
    if step.decision == "ask" and (force_commit or not (step.question and step.question.strip())):
        step.decision = "commit"
    return step


def ids_for_pcodes(hits: List[Hit], pcodes: List[str]) -> List[str]:
    """Map plausible P-codes back to working ids (preserving the model's order, deduped)."""
    seen, out = set(), []
    for p in (pc.upper() for pc in pcodes):
        for h in hits:
            if h.record.p_code.upper() == p and h.id not in seen:
                seen.add(h.id)
                out.append(h.id)
    return out
