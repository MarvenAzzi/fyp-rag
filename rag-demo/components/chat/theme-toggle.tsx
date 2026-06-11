"use client";

import { useTheme } from "next-themes";
import { MoonIcon, SunIcon } from "lucide-react";

// Icons are swapped purely via the `.dark` class (CSS), so there's no React state,
// no setState-in-effect, and no hydration mismatch — next-themes sets the class pre-paint.
export function ThemeToggle() {
  const { setTheme, resolvedTheme } = useTheme();
  return (
    <button
      type="button"
      aria-label="Toggle theme"
      onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
      className="apple-interactive flex size-9 cursor-pointer items-center justify-center rounded-squircle-full text-vibrancy-secondary transition-apple hover:bg-material-thin hover:text-vibrancy-primary"
    >
      <SunIcon className="hidden size-5 dark:block" />
      <MoonIcon className="block size-5 dark:hidden" />
    </button>
  );
}
