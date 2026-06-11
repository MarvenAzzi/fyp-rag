"""Terminal REPL for smoke-testing the agent without the HTTP layer.

Run:  python -m vag_diag.cli
"""
from __future__ import annotations

import json

from langgraph.types import Command

from .graph import extract_interrupt, get_graph


def _print_result(resp: dict) -> None:
    print("\n=== Triage ===")
    print(json.dumps(resp, indent=2))


def main() -> None:
    graph = get_graph()
    config = {"configurable": {"thread_id": "cli-session"}}

    message = input("Describe your car issue:\n> ")
    payload = {"user_input": message, "symptom_text": message, "questions_asked": 0}

    while True:
        for _ in graph.stream(payload, config, stream_mode="updates"):
            pass
        snapshot = graph.get_state(config)
        interrupt = extract_interrupt(snapshot)
        if interrupt is None:
            _print_result(snapshot.values.get("response"))
            break
        answer = input(f"\n{interrupt['question']}\n> ")
        payload = Command(resume=answer)


if __name__ == "__main__":
    main()
