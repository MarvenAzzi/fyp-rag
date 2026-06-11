import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import { cn } from "@/lib/utils";

// ChatGPT-style markdown, styled with Apple vibrancy/material tokens.
// Every renderer strips react-markdown's `node` prop so it never lands on the DOM.
const components: Components = {
  h1: ({ node, ...p }) => <h1 className="text-title-2 font-semibold" {...p} />,
  h2: ({ node, ...p }) => <h2 className="text-title-3 font-semibold" {...p} />,
  h3: ({ node, ...p }) => <h3 className="text-headline font-semibold" {...p} />,
  p: ({ node, ...p }) => <p className="text-body leading-relaxed" {...p} />,
  ul: ({ node, ...p }) => (
    <ul className="list-disc space-y-1 pl-5 marker:text-vibrancy-tertiary" {...p} />
  ),
  ol: ({ node, ...p }) => (
    <ol className="list-decimal space-y-1 pl-5 marker:text-vibrancy-tertiary" {...p} />
  ),
  li: ({ node, ...p }) => <li className="text-body" {...p} />,
  a: ({ node, ...p }) => (
    <a className="text-system-blue underline-offset-4 hover:underline" target="_blank" rel="noreferrer" {...p} />
  ),
  strong: ({ node, ...p }) => <strong className="font-semibold text-vibrancy-primary" {...p} />,
  em: ({ node, ...p }) => <em className="italic" {...p} />,
  hr: () => <hr className="border-vibrancy-separator" />,
  blockquote: ({ node, ...p }) => (
    <blockquote className="border-l-2 border-vibrancy-separator pl-4 text-vibrancy-secondary" {...p} />
  ),
  code: ({ node, className, children, ...rest }) => {
    const isBlock = (className ?? "").includes("language-");
    return isBlock ? (
      <code className={cn("font-mono text-footnote", className)} {...rest}>
        {children}
      </code>
    ) : (
      <code
        className="rounded-squircle-xs bg-material-regular px-1.5 py-0.5 font-mono text-caption-1 text-vibrancy-primary"
        {...rest}
      >
        {children}
      </code>
    );
  },
  pre: ({ node, ...p }) => (
    <pre className="apple-material material-regular overflow-x-auto rounded-squircle-md p-4 text-footnote" {...p} />
  ),
  table: ({ node, ...p }) => (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-subhead tabular-nums" {...p} />
    </div>
  ),
  th: ({ node, ...p }) => (
    <th className="border-b border-vibrancy-separator px-3 py-2 text-left font-semibold text-vibrancy-secondary" {...p} />
  ),
  td: ({ node, ...p }) => (
    <td className="border-b border-vibrancy-separator px-3 py-2 align-top" {...p} />
  ),
};

export function Markdown({ children, className }: { children: string; className?: string }) {
  return (
    <div className={cn("space-y-3 text-body leading-relaxed text-vibrancy-primary", className)}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {children}
      </ReactMarkdown>
    </div>
  );
}
