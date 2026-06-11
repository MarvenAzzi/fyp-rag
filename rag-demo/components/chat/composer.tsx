"use client";

import { useRef, useState } from "react";
import { ArrowUpIcon } from "lucide-react";

export function Composer({
  onSend,
  disabled,
}: {
  onSend: (text: string) => void;
  disabled?: boolean;
}) {
  const [value, setValue] = useState("");
  const taRef = useRef<HTMLTextAreaElement>(null);

  const grow = () => {
    const el = taRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  };

  const submit = () => {
    const text = value.trim();
    if (!text || disabled) return;
    onSend(text);
    setValue("");
    requestAnimationFrame(() => {
      if (taRef.current) taRef.current.style.height = "auto";
    });
  };

  return (
    <div className="apple-material material-chrome border-t border-vibrancy-separator">
      <div className="mx-auto w-full max-w-4xl px-4 py-3">
        <div className="apple-material material-thick flex items-end gap-2 rounded-squircle-xl border border-vibrancy-separator p-2 shadow-depth-raised transition-apple focus-within:border-primary/40">
          <textarea
            ref={taRef}
            value={value}
            rows={1}
            onChange={(e) => {
              setValue(e.target.value);
              grow();
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                submit();
              }
            }}
            placeholder="Describe your car's symptoms…"
            className="max-h-[200px] flex-1 resize-none bg-transparent px-3 py-2 text-body text-vibrancy-primary outline-none placeholder:text-vibrancy-tertiary"
          />
          <button
            type="button"
            onClick={submit}
            disabled={disabled || !value.trim()}
            aria-label="Send message"
            className="apple-interactive flex size-9 shrink-0 cursor-pointer items-center justify-center rounded-squircle-full bg-primary text-primary-foreground transition-apple disabled:cursor-not-allowed disabled:opacity-40"
          >
            <ArrowUpIcon className="size-5" />
          </button>
        </div>
        <p className="mt-2 text-center text-caption-2 text-vibrancy-tertiary">
          Informational triage only · not a substitute for professional inspection · VAG vehicles
        </p>
      </div>
    </div>
  );
}
