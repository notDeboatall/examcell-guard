# End-to-end golden target tests against the synthetic flawed paper and answer key.
# Verifies all 4 planted flaws with mocked Gemini and offline fallback without API key.

from contextlib import ExitStack
import json
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from api.main import create_app
from audit.gemini_client import GeminiClient
from parser.models import Report
from tests.fixtures_builder import ensure_fixtures


def _mock_gemini_client() -> GeminiClient:
    def generate_content(**kwargs: object) -> object:
        prompt = str(kwargs.get("contents", ""))
        if '"level"' in prompt:
            return SimpleNamespace(text='{"level": "Understand"}')
        return SimpleNamespace(
            text='{"suggested": "Design a stack-based expression evaluator with edge-case handling."}'
        )

    fake = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    return GeminiClient(
        api_key="test-key",
        model="gemini-2.5-flash",
        max_retries=0,
        client_factory=lambda: fake,
    )


def _run_full_pipeline(tmp_path: Path, db_name: str, gemini_client: GeminiClient) -> tuple[Report, dict]:
    paths = ensure_fixtures(tmp_path / "fixtures")
    answer_key = json.loads(paths["answer_key"].read_text(encoding="utf-8"))
    client = TestClient(create_app(db_path=tmp_path / db_name, gemini_client=gemini_client))

    with ExitStack() as stack:
        files = [
            ("draft", ("flawed_draft.pdf", stack.enter_context(paths["flawed_draft"].open("rb")), "application/pdf")),
            ("syllabus", ("syllabus.json", stack.enter_context(paths["syllabus"].open("rb")), "application/json")),
            ("past_papers", ("past_2024.pdf", stack.enter_context(paths["past_2024"].open("rb")), "application/pdf")),
            ("past_papers", ("past_2023.docx", stack.enter_context(paths["past_2023"].open("rb")), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
        ]
        up_res = client.post("/upload", files=files, data={"course": answer_key["course"], "year": "2025"})

    assert up_res.status_code == 200
    paper_id = up_res.json()["paper_id"]
    audit_res = client.post(f"/audit/{paper_id}")
    assert audit_res.status_code == 200 and audit_res.json()["status"] == "done"
    rep_res = client.get(f"/report/{paper_id}")
    assert rep_res.status_code == 200
    return Report.model_validate(rep_res.json()), answer_key


def _assert_golden_targets(report: Report, answer_key: dict) -> None:
    expected = answer_key["expected"]

    assert abs(report.scorecard.overlap_pct - expected["overlap_pct_target"]) <= expected["overlap_pct_tolerance"]
    repeat_q_nos = sorted(f.q_no for f in report.flags if f.type == "REPEAT")
    assert repeat_q_nos == sorted(expected["repeat_q_nos"])

    assert report.scorecard.unit_coverage_pct["4"] == expected["unit_4_coverage_pct"]
    unit4_gaps = [f for f in report.flags if f.type == "UNIT_GAP" and f.evidence.get("unit") == 4]
    assert len(unit4_gaps) == 1

    assert report.scorecard.mark_errors == expected["mark_errors"]
    mark_flags = [f for f in report.flags if f.type == "MARK_SUM"]
    assert [f.q_no for f in mark_flags] == expected["mark_sum_q_nos"]

    assert any(f.type == "BLOOM_LOW" for f in report.flags) is expected["bloom_low_triggered"]
    q1_rewrites = [r for r in report.rewrites if r.q_no == expected["rote_question_q_no"]]
    assert len(q1_rewrites) == 1
    assert q1_rewrites[0].original == expected["rote_question_text"]
    assert q1_rewrites[0].target_bloom == expected["rote_rewrite_target_bloom"]


def test_flawed_paper_golden_targets_with_mocked_gemini(tmp_path: Path) -> None:
    report, answer_key = _run_full_pipeline(tmp_path, "mocked.db", _mock_gemini_client())
    _assert_golden_targets(report, answer_key)
    q1_rewrite = next(r for r in report.rewrites if r.q_no == "1")
    assert q1_rewrite.note is None
    assert "Design" in q1_rewrite.suggested


def test_flawed_paper_offline_fallback_without_gemini_key(tmp_path: Path) -> None:
    offline_client = GeminiClient(api_key="", model="")
    report, answer_key = _run_full_pipeline(tmp_path, "offline.db", offline_client)
    _assert_golden_targets(report, answer_key)
    q1_rewrite = next(r for r in report.rewrites if r.q_no == "1")
    assert q1_rewrite.note == "AI_UNAVAILABLE"
    assert q1_rewrite.suggested == "Define a stack."
