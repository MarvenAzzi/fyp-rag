import { ChevronDownIcon, ExternalLinkIcon, GaugeIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import { colorClasses, NEXT_STEP_META, SEVERITY_META } from "@/lib/severity";
import type { Candidate, TriageResponse } from "@/lib/diagnose-types";

function Pill({
  Icon,
  label,
  classes,
}: {
  Icon?: React.ComponentType<{ className?: string }>;
  label: string;
  classes: { text: string; tint: string };
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-squircle-full px-2.5 py-0.5 text-caption-1 font-medium",
        classes.tint,
        classes.text,
      )}
    >
      {Icon ? <Icon className="size-3" /> : null}
      {label}
    </span>
  );
}

function hostname(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

function CandidateCard({ c }: { c: Candidate }) {
  const step = NEXT_STEP_META[c.next_step];
  const stepClasses = colorClasses(step.color);
  const sev = SEVERITY_META[c.severity];
  const sevClasses = colorClasses(sev.color);

  return (
    <details className="group apple-material material-regular rounded-squircle-md p-4 shadow-depth-surface transition-apple open:shadow-depth-raised">
      <summary className="flex cursor-pointer list-none items-center gap-3 [&::-webkit-details-marker]:hidden">
        <span className="font-mono text-headline font-semibold tabular-nums text-vibrancy-primary">
          {c.codes.p_code}
        </span>
        <span className="text-footnote tabular-nums text-vibrancy-tertiary">{c.codes.vag}</span>
        <span className="ml-auto flex items-center gap-2">
          <Pill label={sev.label} classes={sevClasses} />
          <Pill Icon={step.Icon} label={step.label} classes={stepClasses} />
          <ChevronDownIcon className="size-4 text-vibrancy-tertiary transition-transform group-open:rotate-180" />
        </span>
      </summary>
      <div className="mt-3 space-y-3 border-t border-vibrancy-separator pt-3">
        <p className="text-body text-vibrancy-primary">{c.plain_summary}</p>
        <ul className="space-y-1.5">
          {c.symptoms.map((s, i) => (
            <li key={i} className="flex gap-2.5 text-subhead text-vibrancy-secondary">
              <span className={cn("mt-2 size-1 shrink-0 rounded-full", stepClasses.dot)} />
              <span>{s}</span>
            </li>
          ))}
        </ul>
        {c.citations.length > 0 && (
          <div className="flex flex-wrap gap-x-4 gap-y-1 pt-1">
            {c.citations.map((u) => (
              <a
                key={u}
                href={u}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-footnote text-system-blue hover:underline"
              >
                <ExternalLinkIcon className="size-3" />
                {hostname(u)}
              </a>
            ))}
          </div>
        )}
      </div>
    </details>
  );
}

export function TriageResult({ data }: { data: TriageResponse }) {
  const head = NEXT_STEP_META[data.headline_next_step];
  const headClasses = colorClasses(head.color);

  return (
    <div className="flex animate-message-in gap-3">
      <div className="flex size-8 shrink-0 items-center justify-center rounded-squircle-md bg-primary text-primary-foreground shadow-depth-surface">
        <GaugeIcon className="size-4" />
      </div>
      <div className="w-full max-w-[92%] space-y-4">
        {/* Headline */}
        <div className="apple-material material-thick rounded-squircle-lg p-5 shadow-depth-raised">
          <div className="flex items-start gap-3.5">
            <div
              className={cn(
                "flex size-11 shrink-0 items-center justify-center rounded-squircle-md",
                headClasses.tint,
                headClasses.text,
              )}
            >
              <head.Icon className="size-6" />
            </div>
            <div className="flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-title-3 font-semibold text-vibrancy-primary">{head.label}</span>
                {data.source === "web" && (
                  <span className="rounded-squircle-full bg-system-blue/15 px-2 py-0.5 text-caption-2 font-medium text-system-blue">
                    web sources
                  </span>
                )}
              </div>
              <p className="text-subhead text-vibrancy-secondary">{head.blurb}</p>
            </div>
            <span className="shrink-0 text-footnote capitalize text-vibrancy-tertiary">
              {data.confidence} confidence
            </span>
          </div>
        </div>

        {/* Candidates */}
        {data.candidates.length > 0 ? (
          <div className="space-y-2">
            <p className="px-1 text-footnote font-medium uppercase tracking-wide text-vibrancy-tertiary">
              Possible fault codes
            </p>
            {data.candidates.map((c) => (
              <CandidateCard key={`${c.rank}-${c.codes.p_code}`} c={c} />
            ))}
          </div>
        ) : (
          <p className="px-1 text-body text-vibrancy-secondary">
            No matching fault code in the database.
          </p>
        )}

        <p className="px-1 text-footnote text-vibrancy-tertiary">{data.disclaimer}</p>
      </div>
    </div>
  );
}
