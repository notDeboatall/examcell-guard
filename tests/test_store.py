# Unit tests for api.store SQLite persistence and tests.fixtures_builder artifact generation.
# Runs fully offline using pytest tmp_path without touching data/ or external services.

import json
import sqlite3

from docx import Document
import pymupdf as fitz

from api.store import (
    get_audit_status,
    get_paper,
    get_past_papers,
    get_report,
    get_syllabus,
    init_db,
    save_audit_result,
    save_paper,
    save_past_papers,
    save_syllabus,
)
from parser.models import (
    Flag,
    Paper,
    Question,
    Report,
    Rewrite,
    Scorecard,
    Source,
    SubPart,
    Syllabus,
    SyllabusCO,
    SyllabusUnit,
)
from tests.fixtures_builder import ensure_fixtures


def _sample_paper(paper_id: str = "draft_1", role: str = "draft", year: int = 2025) -> Paper:
    q = Question(
        q_no="1",
        text="Define a stack.",
        marks=5,
        unit=1,
        co=["CO1"],
        bloom="Remember",
        sub_parts=[SubPart(label="a", text="Define push.", marks=5)],
        source=Source(file="draft.pdf", page=1),
    )
    return Paper(paper_id=paper_id, role=role, year=year, course="Data Structures", questions=[q])


def _sample_syllabus() -> Syllabus:
    return Syllabus(
        course="Data Structures",
        units=[SyllabusUnit(unit=1, title="Stacks", weightage_pct=20)],
        cos=[SyllabusCO(co="CO1", text="Understand linear structures.", units=[1])],
    )


def _sample_report(paper_id: str = "draft_1") -> Report:
    scorecard = Scorecard(
        overlap_pct=45.45,
        mark_errors=1,
        unit_coverage_pct={"1": 100.0, "4": 0.0},
        co_coverage_pct={"CO1": 100.0},
        bloom_distribution_pct={"Remember": 60.0, "Apply": 40.0},
    )
    flag = Flag(type="MARK_SUM", q_no="3", severity="high", message="Sub-parts sum to 5 != 10", evidence={"expected": 10, "actual": 5})
    rewrite = Rewrite(q_no="1", original="Define a stack.", suggested="Design a stack-based undo system.", target_bloom="Create")
    return Report(paper_id=paper_id, scorecard=scorecard, flags=[flag], rewrites=[rewrite])


def test_init_db_creates_all_tables(tmp_path):
    db_path = tmp_path / "nested" / "test.db"
    init_db(db_path)
    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    finally:
        conn.close()
    assert {"papers", "syllabi", "past_papers", "audits"}.issubset({r[0] for r in rows})


def test_paper_and_syllabus_round_trip(tmp_path):
    db_path = tmp_path / "test.db"
    assert get_paper("missing", db_path) is None
    assert get_syllabus("missing", db_path) is None

    paper = _sample_paper()
    syllabus = _sample_syllabus()
    save_paper(paper, db_path)
    save_syllabus(paper.paper_id, syllabus, db_path)

    assert get_paper(paper.paper_id, db_path) == paper
    assert get_syllabus(paper.paper_id, db_path) == syllabus


def test_past_papers_round_trip_and_update(tmp_path):
    db_path = tmp_path / "test.db"
    assert get_past_papers("draft_1", db_path) == []

    p1 = _sample_paper("past_2024", role="past", year=2024)
    p2 = _sample_paper("past_2023", role="past", year=2023)
    save_past_papers("draft_1", [p1, p2], db_path)
    assert get_past_papers("draft_1", db_path) == [p1, p2]

    p2_updated = p2.model_copy(update={"course": "Algorithms"})
    save_past_papers("draft_1", [p2_updated], db_path)
    loaded = get_past_papers("draft_1", db_path)
    assert loaded == [p1, p2_updated]


def test_audit_status_and_report_round_trip(tmp_path):
    db_path = tmp_path / "test.db"
    assert get_audit_status("missing", db_path) is None
    assert get_report("missing", db_path) is None

    report = _sample_report("draft_1")
    save_audit_result("draft_1", "done", report=report, db_path=db_path)
    status = get_audit_status("draft_1", db_path)
    assert status is not None
    assert status.paper_id == "draft_1"
    assert status.status == "done"
    assert status.error is None
    assert get_report("draft_1", db_path) == report

    save_audit_result("draft_2", "failed", report=None, error="AI_UNAVAILABLE", db_path=db_path)
    failed = get_audit_status("draft_2", db_path)
    assert failed is not None
    assert failed.status == "failed"
    assert failed.error == "AI_UNAVAILABLE"
    assert get_report("draft_2", db_path) is None


def test_ensure_fixtures_builds_valid_artifacts(tmp_path):
    paths = ensure_fixtures(tmp_path / "fixtures")
    assert all(p.exists() for p in paths.values())

    syllabus = Syllabus.model_validate_json(paths["syllabus"].read_text(encoding="utf-8"))
    assert syllabus.course == "Data Structures"
    assert [u.unit for u in syllabus.units] == [1, 2, 3, 4, 5]
    assert [c.co for c in syllabus.cos] == ["CO1", "CO2", "CO3", "CO4"]

    key = json.loads(paths["answer_key"].read_text(encoding="utf-8"))
    assert key["total_questions"] == 11
    assert key["expected"]["unit_gap_units"] == [4]
    assert key["expected"]["mark_sum_q_nos"] == ["3"]

    with fitz.open(str(paths["past_2024"])) as doc_2024:
        text_2024 = "\n".join(page.get_text("text") for page in doc_2024)
    assert "Q10." in text_2024 and "[Unit 4]" in text_2024

    with fitz.open(str(paths["flawed_draft"])) as doc_draft:
        text_draft = "\n".join(page.get_text("text") for page in doc_draft)
    assert "Q11." in text_draft
    assert "Define a stack." in text_draft
    assert "[Unit 4]" not in text_draft
    assert "(a)" in text_draft and "[3]" in text_draft and "[2]" in text_draft

    doc_2023 = Document(str(paths["past_2023"]))
    text_2023 = "\n".join(p.text for p in doc_2023.paragraphs)
    assert "Q8." in text_2023 and "[Unit 4]" in text_2023
