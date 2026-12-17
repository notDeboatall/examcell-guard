# Lightweight SQLite persistence layer for papers, syllabi, past papers, and audit reports.
# Uses Python's built-in sqlite3 and Pydantic JSON serialization with no extra dependencies.

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from audit.config import DEFAULT_DB_PATH
from parser.models import AuditResponse, Paper, Report, Syllabus

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS papers (
    paper_id TEXT PRIMARY KEY,
    role TEXT,
    year INTEGER,
    course TEXT,
    data_json TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS syllabi (
    paper_id TEXT PRIMARY KEY,
    data_json TEXT
);
CREATE TABLE IF NOT EXISTS past_papers (
    draft_paper_id TEXT,
    past_paper_id TEXT,
    data_json TEXT,
    PRIMARY KEY (draft_paper_id, past_paper_id)
);
CREATE TABLE IF NOT EXISTS audits (
    paper_id TEXT PRIMARY KEY,
    status TEXT,
    error TEXT,
    report_json TEXT
);
"""


@contextmanager
def _db_conn(db_path: str | Path = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    """Open a SQLite connection with Row factory, commit on exit, and close cleanly."""
    path_str = str(db_path)
    if path_str != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path_str)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Create all ExamCell-Guard SQLite tables if they do not already exist."""
    with _db_conn(db_path) as conn:
        conn.executescript(_SCHEMA_SQL)


def save_paper(paper: Paper, db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Persist or update a parsed draft or past paper record."""
    init_db(db_path)
    created_at = datetime.now(timezone.utc).isoformat()
    with _db_conn(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO papers
            (paper_id, role, year, course, data_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (paper.paper_id, paper.role, paper.year, paper.course, paper.model_dump_json(), created_at),
        )


def get_paper(paper_id: str, db_path: str | Path = DEFAULT_DB_PATH) -> Paper | None:
    """Load a stored Paper by paper_id, or return None if missing."""
    init_db(db_path)
    with _db_conn(db_path) as conn:
        row = conn.execute("SELECT data_json FROM papers WHERE paper_id = ?", (paper_id,)).fetchone()
    return Paper.model_validate_json(row["data_json"]) if row else None


def save_syllabus(paper_id: str, syllabus: Syllabus, db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Persist or update a Syllabus associated with a draft paper_id."""
    init_db(db_path)
    with _db_conn(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO syllabi (paper_id, data_json) VALUES (?, ?)",
            (paper_id, syllabus.model_dump_json()),
        )


def get_syllabus(paper_id: str, db_path: str | Path = DEFAULT_DB_PATH) -> Syllabus | None:
    """Load a stored Syllabus by draft paper_id, or return None if missing."""
    init_db(db_path)
    with _db_conn(db_path) as conn:
        row = conn.execute("SELECT data_json FROM syllabi WHERE paper_id = ?", (paper_id,)).fetchone()
    return Syllabus.model_validate_json(row["data_json"]) if row else None


def save_past_papers(
    draft_paper_id: str,
    papers: list[Paper],
    db_path: str | Path = DEFAULT_DB_PATH,
) -> None:
    """Persist or update past Paper objects linked to a draft paper_id."""
    init_db(db_path)
    rows = [(draft_paper_id, p.paper_id, p.model_dump_json()) for p in papers]
    with _db_conn(db_path) as conn:
        conn.executemany(
            "INSERT OR REPLACE INTO past_papers (draft_paper_id, past_paper_id, data_json) VALUES (?, ?, ?)",
            rows,
        )


def get_past_papers(draft_paper_id: str, db_path: str | Path = DEFAULT_DB_PATH) -> list[Paper]:
    """Return all past Paper objects linked to draft_paper_id in insertion order."""
    init_db(db_path)
    with _db_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT data_json FROM past_papers WHERE draft_paper_id = ? ORDER BY rowid",
            (draft_paper_id,),
        ).fetchall()
    return [Paper.model_validate_json(r["data_json"]) for r in rows]


def save_audit_result(
    paper_id: str,
    status: str,
    report: Report | None = None,
    error: str | None = None,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> None:
    """Persist the latest audit status, optional error, and optional Report."""
    init_db(db_path)
    report_json = report.model_dump_json() if report is not None else None
    with _db_conn(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO audits (paper_id, status, error, report_json) VALUES (?, ?, ?, ?)",
            (paper_id, status, error, report_json),
        )


def get_audit_status(paper_id: str, db_path: str | Path = DEFAULT_DB_PATH) -> AuditResponse | None:
    """Return AuditResponse status for paper_id, or None if not audited."""
    init_db(db_path)
    with _db_conn(db_path) as conn:
        row = conn.execute(
            "SELECT paper_id, status, error FROM audits WHERE paper_id = ?",
            (paper_id,),
        ).fetchone()
    if row is None:
        return None
    return AuditResponse(paper_id=row["paper_id"], status=row["status"], error=row["error"])


def get_report(paper_id: str, db_path: str | Path = DEFAULT_DB_PATH) -> Report | None:
    """Return the stored Report for paper_id, or None if missing or failed."""
    init_db(db_path)
    with _db_conn(db_path) as conn:
        row = conn.execute("SELECT report_json FROM audits WHERE paper_id = ?", (paper_id,)).fetchone()
    if row is None or row["report_json"] is None:
        return None
    return Report.model_validate_json(row["report_json"])
