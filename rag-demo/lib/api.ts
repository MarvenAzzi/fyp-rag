// Thin SSE client for the FastAPI agent. Native EventSource can't POST a body or read
// response headers, so we use @microsoft/fetch-event-source.
import { fetchEventSource } from "@microsoft/fetch-event-source";
import type { DiagnoseEvent } from "./diagnose-types";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface StreamHandlers {
  onThread?: (threadId: string) => void;
  onEvent: (ev: DiagnoseEvent) => void;
  onError?: (err: unknown) => void;
}

function dispatch(eventName: string, dataStr: string, onEvent: (ev: DiagnoseEvent) => void) {
  let data: unknown = null;
  try {
    data = dataStr ? JSON.parse(dataStr) : null;
  } catch {
    data = dataStr;
  }
  const d = (data ?? {}) as Record<string, unknown>;
  if (eventName === "progress") {
    onEvent({ type: "progress", node: String(d.node ?? "") });
  } else if (eventName === "interrupt") {
    onEvent({
      type: "interrupt",
      kind: d.type === "consent" ? "consent" : "question",
      question: String(d.question ?? ""),
    });
  } else if (eventName === "result") {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    onEvent({ type: "result", data: data as any });
  }
}

async function stream(url: string, body: unknown, h: StreamHandlers): Promise<void> {
  const ctrl = new AbortController();
  let terminal = false;
  try {
    await fetchEventSource(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: ctrl.signal,
      openWhenHidden: true,
      async onopen(res) {
        const tid = res.headers.get("x-thread-id");
        if (tid) h.onThread?.(tid);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
      },
      onmessage(msg) {
        if (!msg.event) return;
        dispatch(msg.event, msg.data, h.onEvent);
        // The agent pauses (interrupt) or finishes (result) — stop listening cleanly.
        if (msg.event === "interrupt" || msg.event === "result") {
          terminal = true;
          ctrl.abort();
        }
      },
      onerror(err) {
        throw err; // rethrow so fetchEventSource stops its retry loop
      },
    });
  } catch (err) {
    const aborted = terminal || (err as Error)?.name === "AbortError";
    if (!aborted) h.onError?.(err);
  }
}

export function startDiagnose(message: string, h: StreamHandlers): Promise<void> {
  return stream(`${API}/diagnose`, { message }, h);
}

export function resumeDiagnose(threadId: string, answer: string, h: StreamHandlers): Promise<void> {
  return stream(`${API}/diagnose/${threadId}/resume`, { answer }, h);
}
