import { GaugeIcon } from "lucide-react";
import { ThemeToggle } from "./theme-toggle";

export function Header() {
  return (
    <header className="apple-material material-chrome z-20 border-b border-vibrancy-separator">
      <div className="mx-auto flex w-full max-w-5xl items-center gap-3 px-4 py-3">
        <div className="flex size-9 items-center justify-center rounded-squircle-md bg-primary text-primary-foreground shadow-depth-surface">
          <GaugeIcon className="size-5" />
        </div>
        <div className="flex flex-col">
          <div className="flex items-center gap-2">
            <span className="text-headline font-semibold text-vibrancy-primary">VAG Triage</span>
            <span className="rounded-squircle-full bg-system-orange/15 px-2 py-0.5 text-caption-2 font-semibold uppercase tracking-wide text-system-orange">
              Alpha
            </span>
          </div>
          <span className="text-footnote text-vibrancy-secondary">
            AI fault diagnosis · VW · Audi · Škoda
          </span>
        </div>
        <div className="ml-auto">
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}
