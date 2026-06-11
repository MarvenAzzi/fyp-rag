"use client";

import { SparklesIcon } from "lucide-react";

const EXAMPLES = [
  "When I stop at a red light, the car starts vibrating.",
  "The lights are dim, electrics feel weak, and the windows open slowly.",
  "Rough idle and hesitation when I accelerate, check engine light is on.",
  "P0301",
];

export function SuggestedPrompts({ onPick }: { onPick: (text: string) => void }) {
  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col items-center gap-7 px-4 text-center">
      <div className="flex size-14 items-center justify-center rounded-squircle-xl bg-primary/10 text-primary shadow-depth-surface">
        <SparklesIcon className="size-7" />
      </div>
      <div className="space-y-2">
        <h1 className="text-large-title font-semibold text-vibrancy-primary">
          What&apos;s your car doing?
        </h1>
        <p className="mx-auto max-w-md text-body text-vibrancy-secondary">
          Describe the symptoms in plain language. I&apos;ll ask a couple of questions, then suggest
          possible fault codes, how urgent they are, and what to do next.
        </p>
      </div>
      <div className="flex flex-wrap justify-center gap-2">
        {EXAMPLES.map((example) => (
          <button
            key={example}
            type="button"
            onClick={() => onPick(example)}
            className="apple-material material-thin apple-interactive cursor-pointer rounded-squircle-full border border-vibrancy-separator px-4 py-2 text-subhead text-vibrancy-primary"
          >
            {example}
          </button>
        ))}
      </div>
    </div>
  );
}
