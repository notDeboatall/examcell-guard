# Integration tests for FastAPI endpoints in api/main.py using TestClient.
# Verifies upload/audit/report lifecycle, CORS headers, and 400/404/422 error contracts.

import json
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from api.main import create_app
from audit.gemini_client import GeminiClient
from parser.models import AuditResponse, ErrorResponse, Report, UploadResponse
from tests.fixtures_builder import ensure_fixtures


def _mock_gemini_client() -> GeminiClient:
    def generate_content(**kwargs: object) -> object:
        prompt = str(kwargs.get("contents", ""))
        if '"level"' in prompt:
            return SimpleNamespace(text='{"level": "Analyze"}')
        return SimpleNamespace(
            text='{"suggested": "Design and evaluate a priority-based queue protocol."}'
        )

    fake = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    return GeminiClient(
        api_key="test-key",
        model="gemini-2.5-flash",
        max_retries=0,
        client_factory=lambda: fake,
    )


def _client_with_fixtures(tmp_path: Path) -> tuple[TestClient, dict[str, Path]]:
    paths = ensure_fixtures(tmp_path / "fixtures")
    app = create_app(db_path=tmp_path / "test.db", gemini_client=_mock_gemini_client())
    return TestClient(app), paths


def test_upload_audit_report_lifecycle(tmp_path: Path) -> None:
    client, paths = _client_with_fixtures(tmp_path)
    with (
        paths["sample_split_1"].open("rb") as draft_f,
        paths["syllabus"].open("rb") as syl_f,
        paths["sample_split_2"].open("rb") as past_f,
    ):
        up_res = client.post(
            "/upload",
            files=[
                ("draft", ("sample_split_1.pdf", draft_f, "application/pdf")),
                ("syllabus", ("syllabus.json", syl_f, "application/json")),
                ("past_papers", ("past_2024.docx", past_f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
            ],
            data={"course": "Data Structures", "year": "2025"},
        )

    assert up_res.status_code == 200
    up_body = UploadResponse.model_validate(up_res.json())
    assert up_body.paper_id.startswith("p_")

    audit_res = client.post(f"/audit/{up_body.paper_id}")
    assert audit_res.status_code == 200
    audit_body = AuditResponse.model_validate(audit_res.json())
    assert audit_body.paper_id == up_body.paper_id
    assert audit_body.status == "done"
    assert audit_body.error is None

    rep_res = client.get(f"/report/{up_body.paper_id}")
    assert rep_res.status_code == 200
    report = Report.model_validate(rep_res.json())
    assert report.paper_id == up_body.paper_id
    assert "Remember" in report.scorecard.bloom_distribution_pct


def test_cors_preflight_and_response_headers(tmp_path: Path) -> None:
    client, _ = _client_with_fixtures(tmp_path)
    preflight = client.options(
        "/upload",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert preflight.status_code in (200, 204)
    assert preflight.headers.get("access-control-allow-origin") in (
        "http://localhost:3000",
        "*",
    )

    resp = client.get("/report/missing", headers={"Origin": "http://localhost:3000"})
    assert resp.status_code == 404
    assert resp.headers.get("access-control-allow-origin") in (
        "http://localhost:3000",
        "*",
    )


def test_bad_file_returns_400(tmp_path: Path) -> None:
    client, paths = _client_with_fixtures(tmp_path)
    with paths["syllabus"].open("rb") as syl_f:
        res = client.post(
            "/upload",
            files=[
                ("draft", ("notes.txt", b"Q1. Define stack.", "text/plain")),
                ("syllabus", ("syllabus.json", syl_f, "application/json")),
            ],
        )
    assert res.status_code == 400
    err = ErrorResponse.model_validate(res.json())
    assert err.error.code == "BAD_FILE"

    with paths["sample_split_1"].open("rb") as draft_f:
        res_syl = client.post(
            "/upload",
            files=[
                ("draft", ("sample_split_1.pdf", draft_f, "application/pdf")),
                ("syllabus", ("syllabus.exe", b"binary", "application/octet-stream")),
            ],
        )
    assert res_syl.status_code == 400
    assert ErrorResponse.model_validate(res_syl.json()).error.code == "BAD_FILE"

    with (
        paths["sample_split_1"].open("rb") as draft_f,
        paths["syllabus"].open("rb") as syl_f,
    ):
        res_past = client.post(
            "/upload",
            files=[
                ("draft", ("sample_split_1.pdf", draft_f, "application/pdf")),
                ("syllabus", ("syllabus.json", syl_f, "application/json")),
                ("past_papers", ("past_2024.txt", b"Q1. Test", "text/plain")),
            ],
        )
    assert res_past.status_code == 400
    assert ErrorResponse.model_validate(res_past.json()).error.code == "BAD_FILE"


def test_parse_failed_returns_422(tmp_path: Path) -> None:
    client, paths = _client_with_fixtures(tmp_path)
    with paths["syllabus"].open("rb") as syl_f:
        res = client.post(
            "/upload",
            files=[
                ("draft", ("broken.pdf", b"not-a-valid-pdf", "application/pdf")),
                ("syllabus", ("syllabus.json", syl_f, "application/json")),
            ],
        )
    assert res.status_code == 422
    assert ErrorResponse.model_validate(res.json()).error.code == "PARSE_FAILED"

    with paths["sample_split_1"].open("rb") as draft_f:
        res_bad_json = client.post(
            "/upload",
            files=[
                ("draft", ("sample_split_1.pdf", draft_f, "application/pdf")),
                ("syllabus", ("syllabus.json", b"{not valid json", "application/json")),
            ],
        )
    assert res_bad_json.status_code == 422
    assert ErrorResponse.model_validate(res_bad_json.json()).error.code == "PARSE_FAILED"


def test_not_found_returns_404(tmp_path: Path) -> None:
    client, _ = _client_with_fixtures(tmp_path)
    audit_missing = client.post("/audit/p_unknown")
    assert audit_missing.status_code == 404
    assert ErrorResponse.model_validate(audit_missing.json()).error.code == "NOT_FOUND"

    report_missing = client.get("/report/p_unknown")
    assert report_missing.status_code == 404
    assert ErrorResponse.model_validate(report_missing.json()).error.code == "NOT_FOUND"
    assert json.loads(report_missing.text)["error"]["code"] == "NOT_FOUND"
