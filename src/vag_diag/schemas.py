"""Pydantic contracts. The output models structurally exclude internal mechanic fields,
so `Common Causes` / `Diagnostic Notes` cannot leak into a user-facing response."""
from __future__ import annotations

from enum import Enum
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class Severity(str, Enum):
    critical = "Critical"
    warning = "Warning"
    info = "Info"


class SafetyFlag(str, Enum):
    unsafe = "unsafe_to_drive"
    caution = "drivable_with_caution"
    cosmetic = "cosmetic"


class NextStep(str, Enum):
    stop_now = "STOP_NOW"
    mechanic_asap = "MECHANIC_ASAP"
    book_soon = "BOOK_SOON"
    monitor = "MONITOR"


# Urgency ladder. Higher rung = more urgent. The matrix and the no-downgrade clamp use these.
RUNG = {
    NextStep.monitor: 1,
    NextStep.book_soon: 2,
    NextStep.mechanic_asap: 3,
    NextStep.stop_now: 4,
}
RUNG_TO_STEP = {v: k for k, v in RUNG.items()}


class SensoryCues(BaseModel):
    """Driver-observable cues per channel. Empty lists are allowed and expected —
    not every fault has a smell or a sound."""
    hear: List[str] = Field(default_factory=list)
    feel: List[str] = Field(default_factory=list)
    smell: List[str] = Field(default_factory=list)
    see: List[str] = Field(default_factory=list)
    dashboard: List[str] = Field(default_factory=list)


class EnrichmentLLM(BaseModel):
    """ONLY the fields the LLM generates during enrichment. The deterministic fields
    (codes, severity, component ids) are assembled separately so the LLM can never
    hallucinate a code or override the authoritative severity."""
    plain_description: str = Field(description="One plain-language sentence a non-mechanic understands.")
    symptoms: List[str] = Field(description="Driver-observable symptoms plausibly caused by this fault.")
    sensory_cues: SensoryCues
    affected_system: str = Field(description="e.g. 'Engine — Valve Timing'.")
    category: str = Field(description="Coarse system bucket, e.g. powertrain, emissions, electrical, braking.")
    safety_flag: SafetyFlag = Field(
        description="Conservative drivability judgment. When unsure, escalate (never downplay)."
    )


class EnrichedRecord(BaseModel):
    """The full per-fault record persisted to data/enriched.jsonl."""
    id: str
    vag_code: int
    p_code: str
    description_raw: str
    severity: Severity
    component_ids: List[str] = Field(default_factory=list)
    # synthesized symptom layer
    plain_description: str
    symptoms: List[str]
    sensory_cues: SensoryCues
    affected_system: str
    category: str
    safety_flag: SafetyFlag
    # internal-only grounding — NEVER serialized into a TriageResponse
    internal_causes: List[str] = Field(default_factory=list)
    internal_notes: str = ""
    enrichment_meta: dict = Field(default_factory=dict)

    def symptom_doc(self) -> str:
        """Text embedded for dense retrieval (the symptom-centric representation)."""
        cues = self.sensory_cues
        parts = [self.plain_description, " ".join(self.symptoms), self.affected_system]
        parts += cues.hear + cues.feel + cues.smell + cues.see + cues.dashboard
        return " | ".join(p for p in parts if p)

    def technical_doc(self) -> str:
        """Text indexed for BM25 (exact codes / component identifiers)."""
        return " ".join(
            [str(self.vag_code), self.p_code, self.description_raw, " ".join(self.component_ids)]
        )

    def rerank_doc(self) -> str:
        """Text shown to the reranker — symptom-centric, no internal fields."""
        return f"{self.p_code} {self.description_raw} :: {self.plain_description} :: {', '.join(self.symptoms)}"


class Codes(BaseModel):
    vag: int
    p_code: str


class Candidate(BaseModel):
    rank: int
    codes: Codes
    plain_summary: str
    symptoms: List[str]
    severity: Severity
    safety_flag: SafetyFlag
    next_step: NextStep
    citations: List[str] = Field(default_factory=list)
    # internal retrieval score — excluded from any serialized output
    score: Optional[float] = Field(default=None, exclude=True)


class TriageResponse(BaseModel):
    source: Literal["dataset", "web"] = "dataset"
    headline_next_step: NextStep
    confidence: Literal["high", "medium", "low"] = "medium"
    questions_asked: int = 0
    no_match: bool = False
    candidates: List[Candidate] = Field(default_factory=list)
    disclaimer: str = "Informational triage only. Not a substitute for professional inspection."
