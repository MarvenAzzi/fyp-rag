"use client";

import { useDiagnose } from "@/hooks/use-diagnose";
import { Header } from "@/components/chat/header";
import { MessageList } from "@/components/chat/message-list";
import { Composer } from "@/components/chat/composer";
import { SuggestedPrompts } from "@/components/chat/suggested-prompts";

export default function Home() {
  const { messages, status, progressNode, send } = useDiagnose();
  const empty = messages.length === 0;

  return (
    <div className="flex h-dvh flex-col bg-background">
      <Header />
      <main className="relative flex-1 overflow-y-auto">
        {empty ? (
          <div className="flex h-full items-center justify-center py-10">
            <SuggestedPrompts onPick={send} />
          </div>
        ) : (
          <MessageList messages={messages} status={status} progressNode={progressNode} />
        )}
      </main>
      <Composer onSend={send} disabled={status === "streaming"} />
    </div>
  );
}
