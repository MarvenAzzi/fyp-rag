"use client";

import { useEffect, useRef } from "react";
import type { ChatMessage } from "@/lib/diagnose-types";
import type { DiagnoseStatus } from "@/hooks/use-diagnose";
import { MessageBubble } from "./message-bubble";
import { TriageResult } from "./triage-result";
import { Thinking } from "./thinking";

export function MessageList({
  messages,
  status,
  progressNode,
}: {
  messages: ChatMessage[];
  status: DiagnoseStatus;
  progressNode: string;
}) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, status]);

  return (
    <div className="mx-auto w-full max-w-4xl space-y-6 px-4 py-8">
      {messages.map((m) =>
        m.kind === "triage" && m.triage ? (
          <TriageResult key={m.id} data={m.triage} />
        ) : (
          <MessageBubble key={m.id} msg={m} />
        ),
      )}
      {status === "streaming" && <Thinking node={progressNode} />}
      <div ref={endRef} />
    </div>
  );
}
