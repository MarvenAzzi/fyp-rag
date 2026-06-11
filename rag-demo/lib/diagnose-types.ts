// Mirrors the backend contract in src/vag_diag/schemas.py (TriageResponse / Candidate).

export type NextStep = "STOP_NOW" | "MECHANIC_ASAP" | "BOOK_SOON" | "MONITOR";
export type Severity = "Critical" | "Warning" | "Info";
export type SafetyFlag = "unsafe_to_drive" | "drivable_with_caution" | "cosmetic";

export interface Candidate {
  rank: number;
  codes: { vag: number; p_code: string };
  plain_summary: string;
  symptoms: string[];
  severity: Severity;
  safety_flag: SafetyFlag;
  next_step: NextStep;
  citations: string[];
}

export interface TriageResponse {
  source: "dataset" | "web";
  headline_next_step: NextStep;
  confidence: "high" | "medium" | "low";
  questions_asked: number;
  no_match: boolean;
  candidates: Candidate[];
  disclaimer: string;
}

// SSE events emitted by the agent backend.
export type DiagnoseEvent =
  | { type: "progress"; node: string }
  | { type: "interrupt"; kind: "question" | "consent"; question: string }
  | { type: "result"; data: TriageResponse };

// Chat model used by the UI.
export type ChatRole = "user" | "assistant";
export type ChatMessageKind = "text" | "question" | "consent" | "triage" | "error";

export interface ChatMessage {
  id: string;
  role: ChatRole;
  kind: ChatMessageKind;
  text?: string;
  triage?: TriageResponse;
}
