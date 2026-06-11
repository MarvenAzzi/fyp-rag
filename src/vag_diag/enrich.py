"""OFFLINE feature engineering: synthesize the driver-symptom layer for every fault.

Run:  python -m vag_diag.enrich

Idempotent: each row is keyed by a hash of its content + prompt version and cached on disk,
so reruns cost nothing and a prompt-version bump invalidates cleanly.
"""
from __future__ import annotations

import hashlib
import json
from typing import Dict, List

import diskcache as dc
from tenacity import retry, stop_after_attempt, wait_exponential
from tqdm import tqdm

from .config import CACHE_DIR, ENRICH_MODEL, ENRICHED_PATH, MAX_SYMPTOMS, PROMPT_VERSION
from .ingest import load_raw
from .schemas import EnrichedRecord, EnrichmentLLM, Severity, SafetyFlag

SYSTEM_PROMPT = (
    "You translate technical VW/Audi/Skoda (VAG) fault-code definitions into the symptoms a "
    "DRIVER would actually notice. You are grounded ONLY in the provided fault data. Never invent "
    "symptoms that this specific fault would not plausibly cause.\n"
    f"- Give at most {MAX_SYMPTOMS} symptoms, in plain everyday language (no part numbers or jargon).\n"
    "- Leave a sensory channel EMPTY if the fault would not produce that cue. Do not force a smell, "
    "sound, or feel that isn't real — fabricated cues are the worst failure here.\n"
    "- safety_flag is a conservative drivability judgment for a layperson:\n"
    "    unsafe_to_drive   = could endanger the driver if they keep driving (brakes, steering, "
    "loss of power/stalling risk, overheating, fire/oil-pressure risk)\n"
    "    drivable_with_caution = a real fault but the car can usually still be driven gently to a shop\n"
    "    cosmetic = informational / no driving impact\n"
    "  When uncertain, ESCALATE (choose the more cautious flag). Never label a Critical fault cosmetic."
)


def _user_prompt(rec: Dict) -> str:
    return (
        f"P-Code: {rec['p_code']}\n"
        f"VAG Code: {rec['vag_code']}\n"
        f"Severity (authoritative): {rec['severity']}\n"
        f"Technical description: {rec['description_raw']}\n"
        f"Known causes (context only, do NOT surface): {', '.join(rec['internal_causes'])}\n"
        f"Diagnostic notes (context only, do NOT surface): {rec['internal_notes']}\n\n"
        "Produce the driver-facing symptom layer for this fault."
    )


def row_hash(rec: Dict) -> str:
    payload = json.dumps(
        {k: rec[k] for k in ("description_raw", "severity", "internal_causes", "internal_notes")},
        sort_keys=True,
    )
    return hashlib.sha256((payload + "|" + PROMPT_VERSION).encode()).hexdigest()


@retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1, min=1, max=20))
def _call_llm(llm, rec: Dict) -> EnrichmentLLM:
    return llm.invoke(
        [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": _user_prompt(rec)}]
    )


def _assemble(rec: Dict, gen: EnrichmentLLM) -> EnrichedRecord:
    return EnrichedRecord(
        id=rec["id"],
        vag_code=rec["vag_code"],
        p_code=rec["p_code"],
        description_raw=rec["description_raw"],
        severity=rec["severity"],
        component_ids=rec["component_ids"],
        plain_description=gen.plain_description,
        symptoms=gen.symptoms[:MAX_SYMPTOMS],
        sensory_cues=gen.sensory_cues,
        affected_system=gen.affected_system,
        category=gen.category,
        safety_flag=gen.safety_flag,
        internal_causes=rec["internal_causes"],
        internal_notes=rec["internal_notes"],
        enrichment_meta={"model": ENRICH_MODEL, "prompt_version": PROMPT_VERSION, "hash": rec["_hash"]},
    )


def _validate(records: List[EnrichedRecord]) -> None:
    problems = []
    for r in records:
        if r.severity == Severity.critical and r.safety_flag == SafetyFlag.cosmetic:
            problems.append(f"{r.id} ({r.p_code}): Critical fault flagged cosmetic — contradiction.")
        if len(r.symptoms) < 2:
            problems.append(f"{r.id} ({r.p_code}): only {len(r.symptoms)} symptom(s).")
    if problems:
        print("\n[validation] issues to review:")
        for p in problems:
            print("  -", p)
    else:
        print("[validation] no contradictions found.")


def enrich_all() -> List[EnrichedRecord]:
    from langchain_openai import ChatOpenAI

    raw = load_raw()
    cache = dc.Cache(str(CACHE_DIR))
    llm = ChatOpenAI(model=ENRICH_MODEL, temperature=0.2).with_structured_output(EnrichmentLLM)

    out: List[EnrichedRecord] = []
    for rec in tqdm(raw, desc="enriching"):
        rec["_hash"] = row_hash(rec)
        if rec["_hash"] in cache:
            gen = EnrichmentLLM(**cache[rec["_hash"]])
        else:
            gen = _call_llm(llm, rec)
            cache[rec["_hash"]] = gen.model_dump()
        out.append(_assemble(rec, gen))

    _validate(out)
    ENRICHED_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(ENRICHED_PATH, "w") as f:
        for r in out:
            f.write(r.model_dump_json() + "\n")
    print(f"Wrote {len(out)} enriched records -> {ENRICHED_PATH}")
    return out


def load_enriched() -> List[EnrichedRecord]:
    with open(ENRICHED_PATH) as f:
        return [EnrichedRecord(**json.loads(line)) for line in f if line.strip()]


if __name__ == "__main__":
    enrich_all()
