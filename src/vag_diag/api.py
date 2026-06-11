"""FastAPI app exposing the agent with SSE streaming.

POST /diagnose                  -> start a conversation; streams progress, then an `interrupt`
                                   (clarifying question / web-search consent) or a `result`.
POST /diagnose/{thread_id}/resume -> answer an interrupt; streams the continuation.

The `x-thread-id` response header carries the conversation id to use for resume.
"""
from __future__ import annotations

import json
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from langgraph.types import Command
from sse_starlette.sse import EventSourceResponse

from .config import CORS_ORIGINS
from .graph import extract_interrupt, get_graph

app = FastAPI(title="VAG Car Fault-Diagnosis Agent")

# Let a browser frontend (e.g. Next.js on :3000) call the API AND read the x-thread-id response
# header. Without expose_headers, browsers hide custom headers cross-origin — so the client could
# never recover the thread id needed to answer a clarifying question via /resume.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["x-thread-id"],
)


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


async def _stream(graph, payload, config):
    async for chunk in graph.astream(payload, config, stream_mode="updates"):
        for node in chunk:
            if node == "__interrupt__":
                continue
            yield {"event": "progress", "data": json.dumps({"node": node})}

    snapshot = graph.get_state(config)
    interrupt = extract_interrupt(snapshot)
    if interrupt is not None:
        yield {"event": "interrupt", "data": json.dumps(interrupt)}
    else:
        yield {"event": "result", "data": json.dumps(snapshot.values.get("response"))}


@app.post("/diagnose")
async def diagnose(request: Request):
    body = await request.json()
    message = (body or {}).get("message", "")
    thread_id = str(uuid.uuid4())
    payload = {"user_input": message, "symptom_text": message, "questions_asked": 0}
    return EventSourceResponse(
        _stream(get_graph(), payload, _config(thread_id)),
        headers={"x-thread-id": thread_id},
    )


@app.post("/diagnose/{thread_id}/resume")
async def resume(thread_id: str, request: Request):
    body = await request.json()
    answer = (body or {}).get("answer", "")
    return EventSourceResponse(
        _stream(get_graph(), Command(resume=answer), _config(thread_id)),
        headers={"x-thread-id": thread_id},
    )


@app.get("/health")
async def health():
    return {"status": "ok"}



