# Unit tests for rule-based Bloom classification, mark distribution, and BLOOM_LOW check.
# Covers all 6 Bloom levels, ambiguous text, first-verb-wins, and severity thresholds.

import pytest

from audit.bloom import bloom_by_verbs, bloom_distribution_pct, check_bloom_low
from audit.config import BLOOM_LOW_THRESHOLD_PCT, BLOOM_ORDER
from parser.models import BloomLevel, Question


def _make_q(q_no: str, marks: float, bloom: BloomLevel | None = None, text: str = "Q") -> Question:
    return Question(q_no=q_no, text=text, marks=marks, unit=1, co=["CO1"], bloom=bloom)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Define a stack.", "Remember"),
        ("Explain the OSI reference model.", "Understand"),
        ("Solve the linear recurrence relation.", "Apply"),
        ("Analyze the time complexity of quicksort.", "Analyze"),
        ("Evaluate the two scheduling algorithms.", "Evaluate"),
        ("Design a normalized database schema.", "Create"),
    ],
)
def test_bloom_by_verbs_all_six_levels(text: str, expected: BloomLevel) -> None:
    assert bloom_by_verbs(text) == expected


def test_bloom_by_verbs_ambiguous_returns_none() -> None:
    assert bloom_by_verbs("Consider an array of integers of size n.") is None
    assert bloom_by_verbs("   ") is None


def test_bloom_by_verbs_first_verb_and_longest_phrase_wins() -> None:
    assert bloom_by_verbs("Define a queue and design a circular buffer.") == "Remember"
    assert bloom_by_verbs("Analyze the protocol and state its rules.") == "Analyze"
    assert bloom_by_verbs("Write the syntax for a SQL join.") == "Remember"
    assert bloom_by_verbs("Write a program for binary search.") == "Apply"


def test_bloom_distribution_pct_empty_and_unassigned() -> None:
    empty_dist = bloom_distribution_pct([])
    assert list(empty_dist.keys()) == list(BLOOM_ORDER)
    assert all(val == 0.0 for val in empty_dist.values())

    unassigned = [_make_q("1", 10, bloom=None)]
    assert all(val == 0.0 for val in bloom_distribution_pct(unassigned).values())


def test_check_bloom_low_thresholds() -> None:
    balanced = [
        _make_q("1", 5, "Remember"),
        _make_q("2", 5, "Analyze"),
    ]
    assert check_bloom_low(balanced) is None

    medium_low = [
        _make_q("1", 6, "Remember"),
        _make_q("2", 4, "Create"),
    ]
    flag_med = check_bloom_low(medium_low)
    assert flag_med is not None
    assert flag_med.type == "BLOOM_LOW"
    assert flag_med.q_no == "PAPER"
    assert flag_med.severity == "medium"
    assert flag_med.evidence == {
        "remember_understand_pct": 60.0,
        "limit_pct": BLOOM_LOW_THRESHOLD_PCT,
    }

    high_low = [
        _make_q("1", 4, "Remember"),
        _make_q("2", 3, "Understand"),
        _make_q("3", 3, "Apply"),
    ]
    flag_high = check_bloom_low(high_low)
    assert flag_high is not None
    assert flag_high.severity == "high"
    assert flag_high.evidence["remember_understand_pct"] == 70.0
