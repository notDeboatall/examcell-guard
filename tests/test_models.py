# Unit tests for parser/models.py contract validation.
# Verifies valid Question/Paper/Syllabus payloads pass and invalid ones fail.

import pytest
from pydantic import ValidationError

from parser.models import Paper, Question, Syllabus


def _valid_question_data() -> dict:
    return {
        "q_no": "3",
        "text": "Explain stack and queue with examples.",
        "marks": 10,
        "unit": 2,
        "co": ["CO2"],
        "bloom": None,
        "sub_parts": [
            {"label": "a", "text": "Define stack.", "marks": 5},
            {"label": "b", "text": "Define queue.", "marks": 5},
        ],
        "source": {"file": "draft.pdf", "page": 2},
    }


def test_valid_question_paper_and_syllabus() -> None:
    q = Question(**_valid_question_data())
    assert q.q_no == "3"
    assert q.marks == 10
    assert len(q.sub_parts) == 2

    minimal_q = Question(
        q_no="1",
        text="Define a stack.",
        marks=2,
        unit=None,
        co=[],
        bloom="Remember",
    )
    assert minimal_q.sub_parts == []
    assert minimal_q.source is None

    paper = Paper(
        paper_id="p_001",
        role="draft",
        year=2024,
        course="Data Structures",
        questions=[q, minimal_q],
        warnings=[],
    )
    assert paper.paper_id == "p_001"

    syllabus = Syllabus(
        course="Data Structures",
        units=[{"unit": 1, "title": "Linear Structures", "weightage_pct": None}],
        cos=[{"co": "CO1", "text": "Understand stacks", "units": [1]}],
    )
    assert syllabus.units[0].weightage_pct is None


@pytest.mark.parametrize("bad_bloom", ["Recall", "remember", "Understand ", 1])
def test_rejects_invalid_bloom(bad_bloom) -> None:
    data = _valid_question_data()
    data["bloom"] = bad_bloom
    with pytest.raises(ValidationError):
        Question(**data)


def test_rejects_missing_q_no_and_frozen_fields() -> None:
    data = _valid_question_data()
    del data["q_no"]
    with pytest.raises(ValidationError):
        Question(**data)

    for frozen_field in ("unit", "co", "bloom"):
        missing = _valid_question_data()
        del missing[frozen_field]
        with pytest.raises(ValidationError):
            Question(**missing)


@pytest.mark.parametrize("bad_marks", ["ten", "10", True])
def test_rejects_marks_as_text_or_bool(bad_marks) -> None:
    data = _valid_question_data()
    data["marks"] = bad_marks
    with pytest.raises(ValidationError):
        Question(**data)
