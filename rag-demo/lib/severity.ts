// Maps backend severity / next_step to Apple system colors, labels, and icons.
// Color is never the only signal — every badge also carries an icon + label.
import {
  OctagonXIcon,
  TriangleAlertIcon,
  CalendarClockIcon,
  EyeIcon,
  type LucideIcon,
} from "lucide-react";
import type { NextStep, Severity } from "./diagnose-types";

export type ColorKey = "red" | "orange" | "yellow" | "green" | "gray";

// Literal class strings so Tailwind's scanner picks them up.
const COLOR_CLASSES: Record<ColorKey, { text: string; dot: string; tint: string }> = {
  red: { text: "text-system-red", dot: "bg-system-red", tint: "bg-system-red/15" },
  orange: { text: "text-system-orange", dot: "bg-system-orange", tint: "bg-system-orange/15" },
  yellow: { text: "text-system-yellow", dot: "bg-system-yellow", tint: "bg-system-yellow/20" },
  green: { text: "text-system-green", dot: "bg-system-green", tint: "bg-system-green/15" },
  gray: { text: "text-vibrancy-secondary", dot: "bg-vibrancy-tertiary", tint: "bg-material-regular" },
};

export function colorClasses(key: ColorKey) {
  return COLOR_CLASSES[key];
}

export const NEXT_STEP_META: Record<
  NextStep,
  { label: string; blurb: string; color: ColorKey; Icon: LucideIcon }
> = {
  STOP_NOW: {
    label: "Stop now",
    blurb: "Pull over safely, don't keep driving, arrange a tow.",
    color: "red",
    Icon: OctagonXIcon,
  },
  MECHANIC_ASAP: {
    label: "Mechanic ASAP",
    blurb: "Get it seen as soon as you can; drive minimally.",
    color: "orange",
    Icon: TriangleAlertIcon,
  },
  BOOK_SOON: {
    label: "Book soon",
    blurb: "Book a service in the next few days; drive gently.",
    color: "yellow",
    Icon: CalendarClockIcon,
  },
  MONITOR: {
    label: "Monitor",
    blurb: "Keep an eye on it; note when it happens.",
    color: "green",
    Icon: EyeIcon,
  },
};

export const SEVERITY_META: Record<Severity, { label: string; color: ColorKey }> = {
  Critical: { label: "Critical", color: "red" },
  Warning: { label: "Warning", color: "orange" },
  Info: { label: "Info", color: "gray" },
};
