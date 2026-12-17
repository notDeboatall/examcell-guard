# Central configuration and thresholds for ExamCell-Guard checks and Gemini client.
# Loads secrets and model settings from .env via python-dotenv; never hardcodes keys.

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "examcell.db"

# Repetition thresholds (brain/05_RULES.md)
QUESTION_MATCH_THRESHOLD: float = 0.60
PAPER_OVERLAP_LIMIT_PCT: float = 35.0
PAST_YEARS_WINDOW: int = 3

# Unit and CO balance thresholds (brain/05_RULES.md)
UNIT_FAIR_MIN_PCT: float = 10.0
UNIT_FAIR_MAX_PCT: float = 40.0

# Bloom's taxonomy thresholds and verb table (brain/05_RULES.md)
BLOOM_ORDER: tuple[str, ...] = (
    "Remember",
    "Understand",
    "Apply",
    "Analyze",
    "Evaluate",
    "Create",
)
BLOOM_LOW_THRESHOLD_PCT: float = 50.0
BLOOM_VERBS: dict[str, tuple[str, ...]] = {
    "Remember": (
        "write the syntax",
        "what is",
        "define",
        "list",
        "state",
        "name",
        "recall",
        "identify",
    ),
    "Understand": (
        "explain",
        "describe",
        "summarize",
        "classify",
        "discuss",
        "illustrate",
        "differentiate",
    ),
    "Apply": (
        "write a program",
        "solve",
        "apply",
        "implement",
        "compute",
        "demonstrate",
        "trace",
        "show",
    ),
    "Analyze": (
        "find the complexity",
        "analyze",
        "compare",
        "derive",
        "examine",
        "distinguish",
    ),
    "Evaluate": (
        "evaluate",
        "justify",
        "critique",
        "assess",
        "recommend",
    ),
    "Create": (
        "design",
        "develop",
        "construct",
        "propose",
        "formulate",
    ),
}

# Gemini client settings (env-backed, no hardcoded model or key)
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "").strip()
GEMINI_TIMEOUT_S: float = float(os.getenv("GEMINI_TIMEOUT_S", "20.0"))
GEMINI_MAX_RETRIES: int = int(os.getenv("GEMINI_MAX_RETRIES", "2"))

# API / CORS defaults for M3 frontend handover
CORS_ORIGINS: list[str] = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,*").split(",")
    if origin.strip()
]
