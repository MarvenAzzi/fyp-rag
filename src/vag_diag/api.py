"""FastAPI app exposing the agent with SSE streaming.

POST /diagnose                  -> start a conversation; streams progress, then an `interrupt`
                                   (clarifying question / web-search consent) or a `result`.
POST /diagnose/{thread_id}/resume -> answer an interrupt; streams the continuation.
POST /diagnose/voice            -> one-shot voice-mode diagnosis; skips clarifying questions,
                                   returns a human-speakable spoken_text string.

The `x-thread-id` response header carries the conversation id to use for resume.
"""
from __future__ import annotations

import json
import os
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from langgraph.types import Command
from openai import AsyncOpenAI
from sse_starlette.sse import EventSourceResponse

from .config import CHAT_MODEL, CORS_ORIGINS, MAX_FOLLOWUPS, OPENAI_API_KEY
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


@app.post("/diagnose/voice/turn")
async def diagnose_voice_turn(request: Request):
    """Interactive voice turn.

    Body: { message?, thread_id?, answer? }
    - First turn:  send `message`, omit `thread_id` and `answer`.
    - Follow-up:   send `answer` + `thread_id` returned from previous turn.

    Returns:
    - { type: "question", thread_id, question, audio_base64 }
    - { type: "result",   thread_id, spoken_text, audio_base64 }

    TTS is generated server-side and embedded in the response so the client
    plays audio immediately without a second round-trip.
    Web-search consent interrupts are auto-accepted.
    """
    import asyncio

    body = await request.json()
    message   = body.get("message", "")
    thread_id = body.get("thread_id") or str(uuid.uuid4())
    answer    = body.get("answer")

    config = _config(thread_id)
    graph  = get_graph()

    if answer is not None:
        async for _ in graph.astream(Command(resume=answer), config, stream_mode="updates"):
            pass
    else:
        payload = {"user_input": message, "symptom_text": message, "questions_asked": 0}
        async for _ in graph.astream(payload, config, stream_mode="updates"):
            pass

    snapshot      = graph.get_state(config)
    interrupt_val = extract_interrupt(snapshot)

    # Auto-accept web-search consent so voice users benefit from live web data
    if interrupt_val is not None and interrupt_val.get("type") == "consent":
        async for _ in graph.astream(Command(resume="yes"), config, stream_mode="updates"):
            pass
        snapshot      = graph.get_state(config)
        interrupt_val = extract_interrupt(snapshot)

    if interrupt_val is not None:
        question = interrupt_val.get("question", "Can you give me more details about your symptoms?")
        audio_b64 = await _tts_base64(question)
        return JSONResponse({
            "type": "question",
            "thread_id": thread_id,
            "question": question,
            "audio_base64": audio_b64,
        })

    triage = snapshot.values.get("response")
    if not triage or triage.get("no_match"):
        spoken_text = (
            "I wasn't able to identify a specific fault code for your symptoms. "
            "To be safe, I recommend having your vehicle inspected by a qualified mechanic."
        )
        audio_b64 = await _tts_base64(spoken_text)
    else:
        # Humanize and generate TTS sequentially (TTS depends on humanized text)
        spoken_text = await _humanize_for_speech(triage)
        audio_b64   = await _tts_base64(spoken_text)

    return JSONResponse({
        "type": "result",
        "thread_id": thread_id,
        "spoken_text": spoken_text,
        "audio_base64": audio_b64,
    })


@app.post("/diagnose/voice")
async def diagnose_voice(request: Request):
    body = await request.json()
    message = (body or {}).get("message", "")
    thread_id = str(uuid.uuid4())
    config = _config(thread_id)
    graph = get_graph()

    # questions_asked = MAX_FOLLOWUPS forces the discriminate node into commit mode
    # immediately — no clarifying questions, one-shot answer for voice.
    payload = {
        "user_input": message,
        "symptom_text": message,
        "questions_asked": MAX_FOLLOWUPS,
    }

    async for _ in graph.astream(payload, config, stream_mode="updates"):
        pass

    snapshot = graph.get_state(config)

    # Auto-decline the web-search consent interrupt if it fires
    if extract_interrupt(snapshot) is not None:
        async for _ in graph.astream(Command(resume="no"), config, stream_mode="updates"):
            pass
        snapshot = graph.get_state(config)

    triage = snapshot.values.get("response")

    if not triage or triage.get("no_match"):
        return JSONResponse({
            "spoken_text": (
                "I wasn't able to identify a specific fault code for your symptoms. "
                "To be safe, I recommend having your vehicle inspected by a qualified mechanic."
            )
        })

    spoken_text = await _humanize_for_speech(triage)
    return JSONResponse({"spoken_text": spoken_text})


async def _humanize_for_speech(triage: dict) -> str:
    client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    prompt = (
        "You are a voice assistant reading a car fault diagnosis result aloud.\n"
        "\n"
        "Rules:\n"
        "- Spell every code character by character: P0302 → 'P zero three zero two', "
        "VAG code 16686 → 'one six six eight six'.\n"
        "- Plain conversational English only — no bullet points, no markdown, no headers.\n"
        "- Describe each fault and its symptoms in natural language.\n"
        "- Close with a clear action recommendation matching the headline_next_step value "
        "(STOP_NOW = stop driving immediately; MECHANIC_ASAP = get it seen soon; "
        "BOOK_SOON = book within the next few days; MONITOR = keep an eye on it).\n"
        "- Final sentence must be: "
        "'This information is for initial guidance only and does not replace a professional diagnosis.'\n"
        "- Write as one continuous spoken passage with no lists or special formatting.\n"
        "\n"
        f"Diagnosis JSON:\n{json.dumps(triage, indent=2)}"
    )
    resp = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=700,
    )
    return resp.choices[0].message.content.strip()


async def _tts_base64(text: str) -> str:
    import base64
    client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    response = await client.audio.speech.create(model="tts-1", voice="nova", input=text)
    audio_bytes = await response.aread()
    return base64.b64encode(audio_bytes).decode("utf-8")


@app.post("/tts")
async def text_to_speech(request: Request):
    import base64

    body = await request.json()
    text = (body or {}).get("text", "")
    if not text:
        return JSONResponse({"error": "No text provided"}, status_code=400)

    client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    response = await client.audio.speech.create(
        model="tts-1",
        voice="nova",
        input=text,
    )
    audio_bytes = await response.aread()
    audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
    return JSONResponse({"audio_base64": audio_b64})


@app.get("/health")
async def health():
    return {"status": "ok"}
