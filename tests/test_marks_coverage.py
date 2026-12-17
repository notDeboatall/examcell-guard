# Unit tests for mark-sum verification and unit/CO coverage balance checks.
# Verifies MARK_SUM, UNIT_GAP, CO_GAP flags, multi-CO splitting, and edge cases.

from audit.coverage import check_coverage
from audit.marks import check_marks
from parser.models import Question, SubPart, Syllabus, SyllabusCO, SyllabusUnit


def _q(
    q_no: str,
    marks: int | float,
    unit: int | None = 1,
    co: list[str] | None = None,
    sub_parts: list[SubPart] | None = None,
) -> Question:
    return Question(
        q_no=q_no,
        text=f"Question {q_no} text",
        marks=marks,
        unit=unit,
        co=co if co is not None else ["CO1"],
        bloom="Understand",
        sub_parts=sub_parts or [],
    )


def test_check_marks_valid_and_skipped() -> None:
    questions = [
        _q(
            "1",
            10,
            sub_parts=[
                SubPart(label="a", text="Part a", marks=4),
                SubPart(label="b", text="Part b", marks=6),
            ],
        ),
        _q("2", 5, sub_parts=[]),
    ]
    errors, flags = check_marks(questions)
    assert errors == 0
    assert flags == []


def test_check_marks_five_mark_mismatch() -> None:
    questions = [
        _q(
            "3",
            10,
            sub_parts=[
                SubPart(label="a", text="Part a", marks=3),
                SubPart(label="b", text="Part b", marks=2),
            ],
        ),
        _q("4", 5),
    ]
    errors, flags = check_marks(questions)
    assert errors == 1
    assert len(flags) == 1
    assert flags[0].type == "MARK_SUM"
    assert flags[0].q_no == "3"
    assert flags[0].severity == "high"
    assert flags[0].evidence == {"expected_marks": 10, "sub_parts_sum": 5}


def test_check_coverage_unit_4_missing_and_co_gap() -> None:
    syllabus = Syllabus(
        course="CS301",
        units=[
            SyllabusUnit(unit=1, title="Intro"),
            SyllabusUnit(unit=2, title="Trees"),
            SyllabusUnit(unit=3, title="Graphs"),
            SyllabusUnit(unit=4, title="DP"),
        ],
        cos=[
            SyllabusCO(co="CO1", text="Understand fundamentals", units=[1]),
            SyllabusCO(co="CO2", text="Apply trees", units=[2, 3]),
            SyllabusCO(co="CO3", text="Design DP", units=[4]),
        ],
    )
    questions = [
        _q("1", 30, unit=1, co=["CO1"]),
        _q("2", 35, unit=2, co=["CO2"]),
        _q("3", 35, unit=3, co=["CO2"]),
    ]
    unit_pct, co_pct, flags = check_coverage(questions, syllabus)
    assert unit_pct == {"1": 30.0, "2": 35.0, "3": 35.0, "4": 0.0}
    assert co_pct == {"CO1": 30.0, "CO2": 70.0, "CO3": 0.0}

    unit_gaps = [f for f in flags if f.type == "UNIT_GAP"]
    co_gaps = [f for f in flags if f.type == "CO_GAP"]
    assert len(unit_gaps) == 1
    assert unit_gaps[0].severity == "high"
    assert unit_gaps[0].evidence["unit"] == 4
    assert len(co_gaps) == 1
    assert co_gaps[0].q_no == "CO3"
    assert co_gaps[0].severity == "high"


def test_check_coverage_multi_co_split_and_weightage_imbalance() -> None:
    syllabus = Syllabus(
        course="CS302",
        units=[
            SyllabusUnit(unit=1, title="U1", weightage_pct=25),
            SyllabusUnit(unit=2, title="U2", weightage_pct=50),
            SyllabusUnit(unit=3, title="U3", weightage_pct=25),
        ],
        cos=[
            SyllabusCO(co="CO1", text="Outcome 1", units=[1]),
            SyllabusCO(co="CO2", text="Outcome 2", units=[2, 3]),
        ],
    )
    questions = [
        _q("1", 50, unit=1, co=["CO1", "CO2"]),
        _q("2", 25, unit=2, co=["CO2"]),
        _q("3", 25, unit=3, co=["CO1"]),
    ]
    unit_pct, co_pct, flags = check_coverage(questions, syllabus)
    assert unit_pct == {"1": 50.0, "2": 25.0, "3": 25.0}
    assert co_pct == {"CO1": 50.0, "CO2": 50.0}
    assert sum(co_pct.values()) == 100.0
    assert {f.evidence["unit"] for f in flags} == {1, 2}
    assert all(f.severity == "medium" for f in flags)


def test_check_coverage_empty_questions() -> None:
    unit_pct, co_pct, flags = check_coverage([], None)
    assert unit_pct == {}
    assert co_pct == {}
    assert flags == []
