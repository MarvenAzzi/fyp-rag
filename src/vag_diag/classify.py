"""Detect explicit fault codes in a user message for the exact-lookup short-circuit."""
from __future__ import annotations

import re
from typing import List, Optional

# OBD-II P-code, e.g. P0011 (also U/B/C codes).
_PCODE_RE = re.compile(r"\b([PpBbCcUu]\d{4})\b") #regex
# 5-digit VAG code, e.g. 16395. Bounded to avoid matching years/odometer-ish numbers loosely.
_VAGCODE_RE = re.compile(r"\b(1[567]\d{3})\b") #regex


def find_pcodes(text: str) -> List[str]:
    return [m.upper() for m in _PCODE_RE.findall(text or "")]


def find_vag_codes(text: str) -> List[int]:
    return [int(m) for m in _VAGCODE_RE.findall(text or "")]


def has_explicit_code(text: str) -> bool:
    return bool(find_pcodes(text) or find_vag_codes(text))


def first_code(text: str) -> Optional[dict]:
    """Return {'kind': 'p'|'vag', 'value': ...} for the first explicit code, else None."""
    p = find_pcodes(text)
    if p:
        return {"kind": "p", "value": p[0]}
    v = find_vag_codes(text)
    if v:
        return {"kind": "vag", "value": v[0]}
    return None


# Example prompt : I found fault code P01942