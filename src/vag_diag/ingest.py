"""Read dataset.xlsx into normalized raw records and extract VAG component identifiers."""
from __future__ import annotations

import re
from typing import Dict, List

from openpyxl import load_workbook

from .config import DATASET_PATH

# VAG component codes like N205, G108, J338 (one letter + 2-4 digits).
_COMPONENT_RE = re.compile(r"\b([A-Z]\d{2,4})\b")

# Header names as they appear in dataset.xlsx.
_COLS = {
    "vag": "VAG Code",
    "pcode": "P-Code",
    "desc": "Description",
    "sev": "Severity",
    "causes": "Common Causes",
    "notes": "Diagnostic Notes",
}


def extract_components(text: str) -> List[str]:
    return sorted(set(_COMPONENT_RE.findall(text or "")))


def load_raw() -> List[Dict]:
    """Return a list of raw dicts, one per fault row."""
    wb = load_workbook(DATASET_PATH, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValueError(f"{DATASET_PATH} is empty")

    header = [str(h).strip() if h is not None else "" for h in rows[0]]
    idx = {key: header.index(col) for key, col in _COLS.items()}

    records: List[Dict] = []
    n = 0
    for row in rows[1:]:
        if row is None or all(c is None for c in row):
            continue
        desc = str(row[idx["desc"]]).strip()
        causes_raw = str(row[idx["causes"]] or "").strip()
        records.append(
            {
                "id": f"row_{n:03d}",
                "vag_code": int(row[idx["vag"]]),
                "p_code": str(row[idx["pcode"]]).strip(),
                "description_raw": desc,
                "severity": str(row[idx["sev"]]).strip(),
                "component_ids": extract_components(desc),
                "internal_causes": [c.strip() for c in causes_raw.split(",") if c.strip()],
                "internal_notes": str(row[idx["notes"]] or "").strip(),
            }
        )
        n += 1
    wb.close()
    return records


if __name__ == "__main__":
    recs = load_raw()
    print(f"Loaded {len(recs)} rows. First record:")
    print(recs[0])
