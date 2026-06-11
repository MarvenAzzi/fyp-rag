"use client";

import { useCallback, useRef, useState } from "react";
import { toast } from "sonner";
import { resumeDiagnose, startDiagnose } from "@/lib/api";
import type { ChatMessage, DiagnoseEvent } from "@/lib/diagnose-types";

export type DiagnoseStatus = "idle" | "streaming" | "awaiting_input" | "done" | "error";

let counter = 0;
const newId = () => `m${counter++}`;

const ERROR_TEXT =
  "I couldn't reach the diagnosis backend. Make sure it's running:\n\n```bash\nuvicorn vag_diag.api:app\n```";

export function useDiagnose() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [status, setStatus] = useState<DiagnoseStatus>("idle");
  const [progressNode, setProgressNode] = useState("");
  const threadRef = useRef<string | null>(null);
  const awaitingRef = useRef(false); // is the next user turn an answer to resume?

  const push = useCallback((m: ChatMessage) => setMessages((prev) => [...prev, m]), []);

  const handleEvent = useCallback(
    (ev: DiagnoseEvent) => {
      if (ev.type === "progress") {
        setProgressNode(ev.node);
      } else if (ev.type === "interrupt") {
        push({
          id: newId(),
          role: "assistant",
          kind: ev.kind === "consent" ? "consent" : "question",
          text: ev.question,
        });
        awaitingRef.current = true;
        setStatus("awaiting_input");
      } else if (ev.type === "result") {
        push({ id: newId(), role: "assistant", kind: "triage", triage: ev.data });
        awaitingRef.current = false;
        threadRef.current = null;
        setStatus("done");
      }
    },
    [push],
  );

  const fail = useCallback(
    (_err: unknown) => {
      push({ id: newId(), role: "assistant", kind: "error", text: ERROR_TEXT });
      awaitingRef.current = false;
      threadRef.current = null;
      setStatus("error");
      toast.error("Backend unreachable", {
        description: "Start the FastAPI server on port 8000.",
      });
    },
    [push],
  );

  const send = useCallback(
    (raw: string) => {
      const content = raw.trim();
      if (!content || status === "streaming") return;

      push({ id: newId(), role: "user", kind: "text", text: content });
      setStatus("streaming");
      setProgressNode("");

      const resuming = awaitingRef.current && threadRef.current;
      awaitingRef.current = false;

      const handlers = {
        onThread: (id: string) => {
          threadRef.current = id;
        },
        onEvent: handleEvent,
        onError: fail,
      };

      const p = resuming
        ? resumeDiagnose(threadRef.current as string, content, handlers)
        : startDiagnose(content, handlers);
      p.catch(() => {}); // surfaced through onError already
    },
    [status, push, handleEvent, fail],
  );

  const reset = useCallback(() => {
    setMessages([]);
    setStatus("idle");
    setProgressNode("");
    threadRef.current = null;
    awaitingRef.current = false;
  }, []);

  return { messages, status, progressNode, send, reset };
}
