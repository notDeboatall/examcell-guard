# Orchestrates all deterministic and AI audit checks on a draft paper and persists reports.
# Exposes PaperNotFoundError, run_audit_on_data (pure), and run_audit (SQLite-backed).

from pathlib import Path

from api.store import (
    get_paper,
    get_past_papers,
    get_syllabus,
    init_db,
    save_audit_result,
)
from audit.bloom import bloom_distribution_pct, check_bloom_low
from audit.bloom_ai import tag_questions_bloom
from audit.config import DEFAULT_DB_PATH
from audit.coverage import check_coverage
from audit.gemini_client import GeminiClient
from audit.marks import check_marks
from audit.rewrite import rewrite_flagged_questions
from audit.similarity import build_repeat_flags, find_repeats, overlap_pct
from parser.models import Flag, Paper, Report, Scorecard, Syllabus


class PaperNotFoundError(Exception):
    """Raised when an audit is requested for a paper_id missing from the store."""


def run_audit_on_data(
    draft: Paper,
    past_papers: list[Paper],
    syllabus: Syllabus | None = None,
    client: GeminiClient | None = None,
) -> Report:
    """Run similarity, marks, coverage, Bloom, and rewrite checks on in-memory data."""
    matches = find_repeats(draft.questions, past_papers, draft_year=draft.year)
    overlap = overlap_pct(matches, len(draft.questions))
    repeat_flags = build_repeat_flags(matches)
    repeat_q_nos = {m.draft_q_no for m in matches}

    mark_errors, mark_flags = check_marks(draft.questions)
    unit_cov, co_cov, cov_flags = check_coverage(draft.questions, syllabus)

    tagged_questions = tag_questions_bloom(draft.questions, client=client)
    bloom_dist = bloom_distribution_pct(tagged_questions)
    bloom_low = check_bloom_low(tagged_questions)

    parse_flags = [
        Flag(type="PARSE_WARNING", q_no="PAPER", severity="low", message=w)
        for w in draft.warnings
    ]
    rewrites = rewrite_flagged_questions(tagged_questions, repeat_q_nos, client=client)
    flags = repeat_flags + mark_flags + cov_flags + ([bloom_low] if bloom_low else []) + parse_flags
    scorecard = Scorecard(
        overlap_pct=overlap,
        mark_errors=mark_errors,
        unit_coverage_pct=unit_cov,
        co_coverage_pct=co_cov,
        bloom_distribution_pct=bloom_dist,
    )
    return Report(paper_id=draft.paper_id, scorecard=scorecard, flags=flags, rewrites=rewrites)


def run_audit(
    paper_id: str,
    db_path: str | Path = DEFAULT_DB_PATH,
    client: GeminiClient | None = None,
) -> Report:
    """Load stored paper, past papers, and syllabus; run audit; and persist the report."""
    init_db(db_path)
    draft = get_paper(paper_id, db_path=db_path)
    if draft is None:
        raise PaperNotFoundError(f"Paper not found: {paper_id}")

    past_papers = get_past_papers(paper_id, db_path=db_path)
    syllabus = get_syllabus(paper_id, db_path=db_path)
    report = run_audit_on_data(draft, past_papers, syllabus=syllabus, client=client)
    save_audit_result(paper_id, "done", report=report, db_path=db_path)
    return report
