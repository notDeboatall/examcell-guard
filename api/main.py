# FastAPI application exposing /upload, /audit/{paper_id}, and /report/{paper_id}.
# Validates uploads, parses papers/syllabi, invokes audit runner, and maps contract errors.

from pathlib import Path
import re
import tempfile
from uuid import uuid4

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from api.store import (
    get_report,
    save_audit_result,
    save_paper,
    save_past_papers,
    save_syllabus,
)
from audit.config import CORS_ORIGINS, DEFAULT_DB_PATH
from audit.gemini_client import GeminiClient
from audit.runner import PaperNotFoundError, run_audit
from parser.models import (
    AuditResponse,
    ErrorCode,
    ErrorDetail,
    ErrorResponse,
    Paper,
    Report,
    Syllabus,
    UploadResponse,
)
from parser.split import parse_paper
from parser.syllabus import parse_syllabus

_PAPER_EXTS = {".pdf", ".docx"}
_SYLLABUS_EXTS = {".json", ".pdf", ".docx", ".txt"}
_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")


def _error_response(status_code: int, code: ErrorCode, message: str) -> JSONResponse:
    """Build a JSONResponse matching the ErrorResponse contract."""
    payload = ErrorResponse(error=ErrorDetail(code=code, message=message)).model_dump()
    return JSONResponse(status_code=status_code, content=payload)


def _safe_filename(upload: UploadFile, allowed_exts: set[str]) -> str | None:
    """Return sanitized filename if extension is allowed, otherwise None."""
    name = Path(upload.filename or "").name
    if not name or Path(name).suffix.lower() not in allowed_exts:
        return None
    return name


def _extract_year(filename: str, fallback_year: int) -> int:
    """Extract a 4-digit year (19xx/20xx) from filename or fall back to default."""
    normalized = Path(filename).stem.replace("_", " ")
    match = _YEAR_RE.search(normalized)
    return int(match.group(1)) if match else fallback_year


async def _write_upload(upload: UploadFile, target_dir: Path, filename: str) -> Path:
    """Persist an uploaded file inside target_dir and return its path."""
    target_dir.mkdir(parents=True, exist_ok=True)
    dest = target_dir / filename
    dest.write_bytes(await upload.read())
    return dest


async def _parse_uploaded_bundle(
    draft: UploadFile,
    syllabus: UploadFile,
    past_papers: list[UploadFile],
    paper_id: str,
    course: str,
    year: int,
) -> tuple[Paper, Syllabus, list[Paper]]:
    """Save uploaded files to a temp dir and parse draft, syllabus, and past papers."""
    draft_name = Path(draft.filename or "draft.pdf").name
    syllabus_name = Path(syllabus.filename or "syllabus.json").name
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)
        draft_path = await _write_upload(draft, root / "draft", draft_name)
        syllabus_path = await _write_upload(syllabus, root / "syllabus", syllabus_name)

        parsed_syllabus = parse_syllabus(syllabus_path, course=course)
        effective_course = course.strip() or parsed_syllabus.course
        draft_paper = parse_paper(
            draft_path, paper_id=paper_id, role="draft", year=year, course=effective_course
        )

        parsed_pasts: list[Paper] = []
        for idx, past_file in enumerate(past_papers):
            past_name = Path(past_file.filename or f"past_{idx}.pdf").name
            past_path = await _write_upload(past_file, root / f"past_{idx}", past_name)
            past_year = _extract_year(past_name, year - idx - 1)
            parsed_pasts.append(
                parse_paper(
                    past_path,
                    paper_id=f"{paper_id}_past_{idx}",
                    role="past",
                    year=past_year,
                    course=effective_course,
                )
            )
    return draft_paper, parsed_syllabus, parsed_pasts


def _validate_upload_files(
    draft: UploadFile,
    syllabus: UploadFile,
    past_papers: list[UploadFile],
) -> str | None:
    """Return an error message if any uploaded file has an unsupported extension."""
    if _safe_filename(draft, _PAPER_EXTS) is None:
        return "Draft file must have a .pdf or .docx extension."
    if _safe_filename(syllabus, _SYLLABUS_EXTS) is None:
        return "Syllabus file must have a .json, .pdf, .docx, or .txt extension."
    for past in past_papers:
        if _safe_filename(past, _PAPER_EXTS) is None:
            return f"Past paper '{past.filename}' must have a .pdf or .docx extension."
    return None


def _register_upload_route(app: FastAPI, active_db: Path) -> None:
    """Register POST /upload endpoint on the FastAPI app."""

    @app.post("/upload", response_model=UploadResponse)
    async def upload_paper(
        draft: UploadFile = File(...),
        syllabus: UploadFile = File(...),
        past_papers: list[UploadFile] = File(default=[]),
        course: str = Form(""),
        year: int = Form(2025),
    ) -> UploadResponse | JSONResponse:
        if err := _validate_upload_files(draft, syllabus, past_papers):
            return _error_response(400, "BAD_FILE", err)

        paper_id = f"p_{uuid4().hex[:8]}"
        try:
            draft_paper, parsed_syllabus, parsed_pasts = await _parse_uploaded_bundle(
                draft, syllabus, past_papers, paper_id, course, year
            )
        except (ValueError, ValidationError, OSError) as exc:
            return _error_response(422, "PARSE_FAILED", str(exc))

        save_paper(draft_paper, db_path=active_db)
        save_syllabus(paper_id, parsed_syllabus, db_path=active_db)
        if parsed_pasts:
            save_past_papers(paper_id, parsed_pasts, db_path=active_db)
        return UploadResponse(paper_id=paper_id, warnings=draft_paper.warnings)


def _register_audit_routes(
    app: FastAPI,
    active_db: Path,
    gemini_client: GeminiClient | None,
) -> None:
    """Register POST /audit/{paper_id} and GET /report/{paper_id} routes."""

    @app.post("/audit/{paper_id}", response_model=AuditResponse)
    def audit_paper(paper_id: str) -> AuditResponse | JSONResponse:
        try:
            run_audit(paper_id, db_path=active_db, client=gemini_client)
        except PaperNotFoundError as exc:
            return _error_response(404, "NOT_FOUND", str(exc))
        except (ValueError, RuntimeError) as exc:
            save_audit_result(paper_id, "failed", error=str(exc), db_path=active_db)
            return AuditResponse(paper_id=paper_id, status="failed", error=str(exc))
        return AuditResponse(paper_id=paper_id, status="done", error=None)

    @app.get("/report/{paper_id}", response_model=Report)
    def get_audit_report(paper_id: str) -> Report | JSONResponse:
        report = get_report(paper_id, db_path=active_db)
        if report is None:
            return _error_response(404, "NOT_FOUND", f"Report not found: {paper_id}")
        return report


def create_app(
    db_path: Path | None = None,
    gemini_client: GeminiClient | None = None,
) -> FastAPI:
    """Create and configure the ExamCell-Guard FastAPI application."""
    active_db = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    app = FastAPI(title="ExamCell-Guard API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials="*" not in CORS_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    _register_upload_route(app, active_db)
    _register_audit_routes(app, active_db, gemini_client)
    return app


app = create_app()
