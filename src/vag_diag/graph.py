"""The LangGraph differential-diagnosis state machine.

Flow:
    classify ──exact code──► finalize
       │ symptoms
       ▼
    retrieve (broad, once) ──► discriminate ──commit──► finalize
                                   │ ask (≤MAX_FOLLOWUPS)        │ none
                                   ▼                             ▼
                              ask (interrupt) ──► discriminate  web_offer (interrupt)
                              (narrows working set;              │ yes        │ no
                               no re-retrieval)                  ▼            ▼
                                                            web_search ──► finalize

The ask→discriminate loop narrows the working candidate set with each answer (the model returns
the still-plausible codes) instead of re-querying from scratch — so answers actually filter.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List, Optional, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from .classify import first_code
from .config import MAX_FOLLOWUPS, WORKING_K
from .discriminate import cosine_no_match, ids_for_pcodes, llm_step
from .output import build_response, no_match_response
from .retrieval import Hit, get_retriever
from .websearch import web_triage


class TriageState(TypedDict, total=False):
    user_input: str
    symptom_text: str
    questions_asked: int
    asked_questions: List[str]
    mode: str               # "exact" | "triage" | "web"
    working_ids: List[str]
    cosine: dict
    pending_question: Optional[str]
    decision_action: Optional[str]
    web_consent: bool
    response: dict


# --- helpers --------------------------------------------------------------
def _hits(state: TriageState) -> List[Hit]:
    r = get_retriever()
    cos = state.get("cosine", {})
    out: List[Hit] = []
    for _id in state.get("working_ids", []):
        rec = r.records.get(_id)
        if rec is not None:
            out.append(Hit(id=_id, record=rec, score=cos.get(_id, 0.0)))
    return out


def _is_yes(answer) -> bool:
    return str(answer).strip().lower() in {"y", "yes", "yeah", "yep", "ok", "okay", "sure", "please", "true"}


# --- nodes ----------------------------------------------------------------
def classify_node(state: TriageState) -> dict:
    text = state["user_input"]
    code = first_code(text)
    if code:
        hit = get_retriever().by_code(code["kind"], code["value"])
        if hit:
            return {"mode": "exact", "working_ids": [hit.id], "cosine": {hit.id: 1.0}, "symptom_text": text}
    return {"mode": "triage", "symptom_text": text, "questions_asked": state.get("questions_asked", 0)}


def retrieve_node(state: TriageState) -> dict:
    hits = get_retriever().retrieve(state["symptom_text"], method="hybrid", use_reranker=False, k=WORKING_K)
    return {"working_ids": [h.id for h in hits], "cosine": {h.id: h.score for h in hits}}


def discriminate_node(state: TriageState) -> dict:
    hits = _hits(state)
    if cosine_no_match(hits):
        return {"decision_action": "none"}
    force = state.get("questions_asked", 0) >= MAX_FOLLOWUPS  # final ranking pass, no more asking
    step = llm_step(state["symptom_text"], hits, state.get("asked_questions", []), force_commit=force)
    narrowed = ids_for_pcodes(hits, step.plausible_pcodes) or [h.id for h in hits]
    update = {"decision_action": step.decision, "working_ids": narrowed}
    if step.decision == "ask":
        update["pending_question"] = step.question
    return update


def ask_node(state: TriageState) -> dict:
    q = state["pending_question"]
    answer = interrupt({"type": "question", "question": q})
    return {
        "symptom_text": f"{state['symptom_text']} [Q: {q} A: {answer}]",
        "questions_asked": state.get("questions_asked", 0) + 1,
        "asked_questions": state.get("asked_questions", []) + [q],
    }


def web_offer_node(state: TriageState) -> dict:
    answer = interrupt(
        {
            "type": "consent",
            "question": "I couldn't find a confident match in my database. "
            "Want me to search official VW/Audi/Skoda sources?",
        }
    )
    return {"web_consent": _is_yes(answer), "mode": "web" if _is_yes(answer) else "triage"}


def web_search_node(state: TriageState) -> dict:
    return {"response": web_triage(state["symptom_text"]).model_dump(mode="json")}


def finalize_node(state: TriageState) -> dict:
    if state.get("response"):  # web path already produced one
        return {}
    hits = _hits(state)
    if state.get("decision_action") == "none" and not state.get("web_consent"):
        resp = no_match_response(state.get("questions_asked", 0))
    elif state.get("mode") == "exact":
        resp = build_response(hits, 0, confidence="high")
    elif hits:
        conf = "high" if state.get("questions_asked", 0) > 0 else "medium"
        resp = build_response(hits, state.get("questions_asked", 0), confidence=conf)
    else:
        resp = no_match_response(state.get("questions_asked", 0))
    return {"response": resp.model_dump(mode="json")}


# --- routing --------------------------------------------------------------
def _route_after_classify(state: TriageState) -> str:
    return "finalize" if state.get("mode") == "exact" else "retrieve"


def _route_after_discriminate(state: TriageState) -> str:
    action = state.get("decision_action")
    if action == "ask":
        return "finalize" if state.get("questions_asked", 0) >= MAX_FOLLOWUPS else "ask"
    if action == "none":
        return "web_offer"
    return "finalize"  # commit


def _route_after_web_offer(state: TriageState) -> str:
    return "web_search" if state.get("web_consent") else "finalize"


def build_graph():
    g = StateGraph(TriageState)
    g.add_node("classify", classify_node)
    g.add_node("retrieve", retrieve_node)
    g.add_node("discriminate", discriminate_node)
    g.add_node("ask", ask_node)
    g.add_node("web_offer", web_offer_node)
    g.add_node("web_search", web_search_node)
    g.add_node("finalize", finalize_node)

    g.add_edge(START, "classify")
    g.add_conditional_edges("classify", _route_after_classify, {"retrieve": "retrieve", "finalize": "finalize"})
    g.add_edge("retrieve", "discriminate")
    g.add_conditional_edges(
        "discriminate",
        _route_after_discriminate,
        {"ask": "ask", "web_offer": "web_offer", "finalize": "finalize"},
    )
    g.add_edge("ask", "discriminate")  # narrowing loop — no re-retrieval
    g.add_conditional_edges("web_offer", _route_after_web_offer, {"web_search": "web_search", "finalize": "finalize"})
    g.add_edge("web_search", "finalize")
    g.add_edge("finalize", END)

    return g.compile(checkpointer=MemorySaver())


@lru_cache(maxsize=1)
def get_graph():
    return build_graph()


def extract_interrupt(snapshot) -> Optional[dict]:
    for task in getattr(snapshot, "tasks", ()):
        for itr in getattr(task, "interrupts", ()):
            return itr.value
    return None
