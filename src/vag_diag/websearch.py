"""Consented web-search fallback, restricted to OFFICIAL sources only.

Triggered only when the dataset yields no confident match and the user opts in. Results are
constrained to an allowlist enforced entirely in code (DuckDuckGo needs no API key), mapped into
the same TriageResponse shape with citations, and hedged (low confidence, conservative next_step).
"""
from __future__ import annotations

from typing import List
from urllib.parse import urlparse

from .config import CHAT_MODEL, WEB_ALLOWLIST, WEB_EXCLUDE
from .matrix import at_least, base_next_step, headline
from .schemas import Candidate, NextStep, TriageResponse

_WEB_PROMPT = (
    "You are a car-fault triage assistant for VW/Audi/Skoda (VAG) vehicles. Using ONLY the official "
    "sources below, identify the most likely fault(s) for the driver's report. For each, give the "
    "fault code(s) if stated, a plain-language summary, driver-observable symptoms, a severity "
    "(Critical/Warning/Info) and a safety_flag (unsafe_to_drive/drivable_with_caution/cosmetic). "
    "Do NOT give repair or mechanical instructions. If the sources don't support a fault, return "
    "no candidates.\n\nDriver report: {query}\n\nOfficial sources:\n{context}"
)


def _host(url: str) -> str:
    return urlparse(url).netloc.lower().removeprefix("www.")


def _allowed(url: str) -> bool:
    host = _host(url)
    if any(host == d or host.endswith("." + d) for d in WEB_EXCLUDE):
        return False
    return any(host == d or host.endswith("." + d) for d in WEB_ALLOWLIST)


def web_triage(query: str) -> TriageResponse:
    from ddgs import DDGS

    # DuckDuckGo needs no API key. It has no native domain filter, so we over-fetch and enforce
    # the official-sources allowlist entirely in code (this IS the safety guarantee, not an extra).
    try:
        raw = list(DDGS().text(f"VW Audi Skoda fault {query}", max_results=25))
    except Exception:
        raw = []
    results = [
        {"url": r.get("href", ""), "title": r.get("title", ""), "content": r.get("body", "")}
        for r in raw
        if _allowed(r.get("href", ""))
    ]
    if not results:
        return TriageResponse(
            source="web",
            headline_next_step=NextStep.book_soon,
            confidence="low",
            no_match=True,
            candidates=[],
        )

    citations = [r["url"] for r in results]
    context = "\n\n".join(f"[{i}] {r.get('title','')} ({r['url']})\n{r.get('content','')}" for i, r in enumerate(results))

    from langchain_openai import ChatOpenAI

    llm = ChatOpenAI(model=CHAT_MODEL, temperature=0.1).with_structured_output(TriageResponse)
    resp: TriageResponse = llm.invoke(_WEB_PROMPT.format(query=query, context=context))

    # Hardening: force web provenance, recompute next_step via the matrix, hedge, attach citations.
    resp.source = "web"
    resp.confidence = "low"
    fixed: List[Candidate] = []
    for i, c in enumerate(resp.candidates, start=1):
        c.rank = i
        c.next_step = at_least(base_next_step(c.severity, c.safety_flag), NextStep.book_soon)
        if not c.citations:
            c.citations = citations[:3]
        fixed.append(c)
    resp.candidates = fixed
    resp.no_match = not fixed
    resp.headline_next_step = (
        headline([c.next_step for c in fixed]) if fixed else NextStep.book_soon
    )
    return resp
