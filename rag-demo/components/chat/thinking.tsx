import { GaugeIcon } from "lucide-react";

const NODE_LABELS: Record<string, string> = {
  classify: "Reading your symptoms",
  retrieve: "Searching the fault database",
  discriminate: "Narrowing it down",
  ask: "Thinking of a question",
  web_offer: "Checking options",
  web_search: "Searching official sources",
  finalize: "Preparing your triage",
};

export function Thinking({ node }: { node?: string }) {
  const label = (node && NODE_LABELS[node]) ?? "Thinking";
  return (
    <div className="flex animate-message-in gap-3">
      <div className="flex size-8 shrink-0 items-center justify-center rounded-squircle-md bg-primary text-primary-foreground shadow-depth-surface">
        <GaugeIcon className="size-4" />
      </div>
      <div className="apple-material material-regular flex items-center gap-2.5 rounded-squircle-lg rounded-bl-sm px-4 py-3 shadow-depth-surface">
        <span className="flex gap-1">
          {[0, 1, 2].map((i) => (
            <span
              key={i}
              className="size-1.5 rounded-full bg-vibrancy-tertiary"
              style={{ animation: `apple-typing 1.1s ${i * 0.16}s infinite` }}
            />
          ))}
        </span>
        <span className="text-subhead text-vibrancy-secondary">{label}…</span>
      </div>
    </div>
  );
}
