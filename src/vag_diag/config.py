"""Central configuration: paths, model names, retrieval params, thresholds, web allowlist."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ---- Paths ---------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = ROOT / "dataset.xlsx"
DATA_DIR = ROOT / "data"
ENRICHED_PATH = DATA_DIR / "enriched.jsonl"
INDEX_DIR = DATA_DIR / "index"
VECTORS_PATH = INDEX_DIR / "vectors.npy"
DOCS_PATH = INDEX_DIR / "docs.jsonl"
CACHE_DIR = DATA_DIR / ".cache"

# ---- Models --------------------------------------------------------------
CHAT_MODEL = os.getenv("VAG_CHAT_MODEL", "gpt-4o")
ENRICH_MODEL = os.getenv("VAG_ENRICH_MODEL", "gpt-4o")
DISCRIMINATE_MODEL = os.getenv("VAG_DISCRIMINATE_MODEL", "gpt-4o-mini")  # cheap; 1 call per follow-up
EMBED_MODEL = os.getenv("VAG_EMBED_MODEL", "text-embedding-3-small")
RERANK_MODEL = os.getenv("VAG_RERANK_MODEL", "rerank-english-v3.0")

# ---- Retrieval params ----------------------------------------------------
FETCH_K = 20          # candidates pulled from each arm (vector / bm25)
# 10 from vector
# 10 bm25 
# in total = 20
FUSE_K = 12           # kept after RRF fusion
# removing last 8 , keeping to 12 
WORKING_K = 10        # candidates carried into the differential-diagnosis loop
TOP_K = 5             # final candidates returned to the user
RRF_C = 60            # reciprocal-rank-fusion constant

# ---- Decision thresholds (operate on DENSE COSINE similarity) ------------
# Measured on this corpus: real symptom matches ~0.5-0.7, unrelated noise ~0.25-0.30.
NO_MATCH_THRESHOLD = 0.35      # best candidate below this -> honest no-match -> offer web
CONF_TOP_THRESHOLD = 0.60      # top candidate at least this strong ...
CONF_MARGIN_THRESHOLD = 0.06   # ...AND this far ahead of #2 -> commit without asking
INFO_GAIN_FLOOR = 0.15         # best discriminator below this -> commit (no useful question)
MAX_FOLLOWUPS = 3

# ---- Enrichment ----------------------------------------------------------
PROMPT_VERSION = "v1"
MAX_SYMPTOMS = 5

# ---- Web fallback: OFFICIAL SOURCES ONLY ---------------------------------
# Curate this list. Keep it to manufacturer/standards/authoritative references only.
# Forums, blogs, social and video are excluded by construction below.
WEB_ALLOWLIST = [
    "volkswagen.com",
    "vw.com",
    "audi.com",
    "skoda-auto.com",
    "cupraofficial.com",
    "seat.com",
    "nhtsa.gov",
    "sae.org",
]
WEB_EXCLUDE = [
    "reddit.com",
    "quora.com",
    "youtube.com",
    "facebook.com",
    "x.com",
    "twitter.com",
]

# ---- API keys (read lazily by the components that need them) --------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
# Web fallback uses DuckDuckGo (ddgs) — no API key required.

# ---- CORS: browser origins allowed to call the API ------------------------
# Comma-separated env override, e.g. VAG_CORS_ORIGINS=http://localhost:3000,https://myapp.com
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("VAG_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if o.strip()
]
