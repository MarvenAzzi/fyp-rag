import { CarIcon, GaugeIcon } from "lucide-react";
import { Markdown } from "@/components/markdown";
import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/lib/diagnose-types";

function AssistantAvatar() {
  return (
    <div className="flex size-8 shrink-0 items-center justify-center rounded-squircle-md bg-primary text-primary-foreground shadow-depth-surface">
      <GaugeIcon className="size-4" />
    </div>
  );
}

function UserAvatar() {
  return (
    <div className="flex size-8 shrink-0 items-center justify-center rounded-squircle-md bg-material-regular text-vibrancy-secondary">
      <CarIcon className="size-4" />
    </div>
  );
}

export function MessageBubble({ msg }: { msg: ChatMessage }) {
  if (msg.role === "user") {
    return (
      <div className="flex animate-message-in justify-end gap-3">
        <div className="max-w-[80%] whitespace-pre-wrap rounded-squircle-lg rounded-br-sm bg-primary px-4 py-2.5 text-body text-primary-foreground shadow-depth-surface">
          {msg.text}
        </div>
        <UserAvatar />
      </div>
    );
  }

  const isError = msg.kind === "error";
  return (
    <div className="flex animate-message-in gap-3">
      <AssistantAvatar />
      <div
        className={cn(
          "max-w-[80%] rounded-squircle-lg rounded-bl-sm px-4 py-3 shadow-depth-surface",
          isError ? "bg-system-red/10" : "apple-material material-regular",
        )}
      >
        <Markdown className={isError ? "text-system-red" : undefined}>{msg.text ?? ""}</Markdown>
        {msg.kind === "consent" && (
          <p className="mt-2 text-footnote text-vibrancy-tertiary">
            Reply “yes” to search official sources, or “no”.
          </p>
        )}
      </div>
    </div>
  );
}
