# Rule-based Bloom's taxonomy classification, distribution, and BLOOM_LOW audit check.
# Uses verb tables and thresholds from audit/config.py with zero network or DB side effects.

import re
from typing import cast

from audit.config import BLOOM_LOW_THRESHOLD_PCT, BLOOM_ORDER, BLOOM_VERBS
from parser.models import BloomLevel, Flag, Question

_COMPILED_VERBS: list[tuple[int, str, str, re.Pattern[str]]] = [
    (
        idx,
        level,
        verb,
        re.compile(rf"\b{re.escape(verb.lower())}\b"),
    )
    for idx, level in enumerate(BLOOM_ORDER)
    for verb in BLOOM_VERBS.get(level, ())
]


def bloom_by_verbs(text: str) -> BloomLevel | None:
    """Return the Bloom level of the first command verb in text, or None if ambiguous."""
    lowered = text.lower().strip()
    if not lowered:
        return None

    best_key: tuple[int, int, int] | None = None
    best_level: str | None = None
    for order_idx, level, verb, pattern in _COMPILED_VERBS:
        match = pattern.search(lowered)
        if match is None:
            continue
        candidate_key = (match.start(), -len(verb), order_idx)
        if best_key is None or candidate_key < best_key:
            best_key = candidate_key
            best_level = level

    return cast(BloomLevel, best_level) if best_level is not None else None


def bloom_distribution_pct(questions: list[Question]) -> dict[str, float]:
    """Compute percentage of marks per Bloom level across all 6 BLOOM_ORDER levels."""
    totals: dict[str, float] = {level: 0.0 for level in BLOOM_ORDER}
    total_marks = sum(float(q.marks) for q in questions)
    if total_marks <= 0.0:
        return totals

    for question in questions:
        if question.bloom in totals:
            totals[question.bloom] += float(question.marks)

    return {
        level: round((marks / total_marks) * 100.0, 2)
        for level, marks in totals.items()
    }


def check_bloom_low(questions: list[Question]) -> Flag | None:
    """Flag the paper if Remember + Understand marks exceed BLOOM_LOW_THRESHOLD_PCT."""
    distribution = bloom_distribution_pct(questions)
    share = distribution["Remember"] + distribution["Understand"]
    if share <= BLOOM_LOW_THRESHOLD_PCT:
        return None

    rounded_share = round(share, 2)
    severity = "high" if rounded_share >= 70.0 else "medium"
    return Flag(
        type="BLOOM_LOW",
        q_no="PAPER",
        severity=severity,
        message=(
            f"{rounded_share}% of marks are Remember/Understand "
            f"(limit {BLOOM_LOW_THRESHOLD_PCT}%)."
        ),
        evidence={
            "remember_understand_pct": rounded_share,
            "limit_pct": BLOOM_LOW_THRESHOLD_PCT,
        },
    )
