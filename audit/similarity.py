# TF-IDF and cosine similarity repetition detection against recent past papers.
# Pure functions for text preprocessing, repeat matching, overlap %, and REPEAT flags.

from dataclasses import dataclass
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from audit.config import PAST_YEARS_WINDOW, QUESTION_MATCH_THRESHOLD
from parser.models import Flag, Paper, Question

_LEADING_QNO_RE = re.compile(
    r"^\s*(?:q(?:uestion)?\s*\.?\s*)?\d+[a-z]?(?:\s*\([a-z0-9]{1,3}\))?\s*[:.)\-]?\s*"
)
_LEADING_SUB_RE = re.compile(r"^\s*\([a-z0-9]{1,3}\)\s*")
_MARKS_RE = re.compile(
    r"[\[(]\s*\d+(?:\.\d+)?\s*(?:marks?|m)?\s*[\])]",
    re.IGNORECASE,
)
_CO_UNIT_RE = re.compile(
    r"[\[(]\s*(?:(?:co|unit)\s*[-:]?\s*\d+[\s,;:]*)+\s*[\])]"
    r"|\b(?:co|unit)\s*[-:]?\s*\d+\b\s*[:.\-]?",
    re.IGNORECASE,
)
_WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class RepeatMatch:
    """Best past-paper match above threshold for a single draft question."""

    draft_q_no: str
    matched_year: int
    matched_q_no: str
    score: float


def preprocess_question(text: str) -> str:
    """Normalize question text by removing numbers, mark tags, and unit/CO markers."""
    cleaned = text.lower()
    cleaned = _LEADING_QNO_RE.sub("", cleaned)
    cleaned = _LEADING_SUB_RE.sub("", cleaned)
    cleaned = _MARKS_RE.sub(" ", cleaned)
    cleaned = _CO_UNIT_RE.sub(" ", cleaned)
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


def _filter_recent_papers(
    past_papers: list[Paper],
    draft_year: int | None,
) -> list[Paper]:
    """Filter past papers to the configured PAST_YEARS_WINDOW."""
    if not past_papers:
        return []
    if draft_year is not None:
        min_year = draft_year - PAST_YEARS_WINDOW
        return [p for p in past_papers if min_year <= p.year <= draft_year]
    max_year = max(p.year for p in past_papers)
    min_year = max_year - PAST_YEARS_WINDOW
    return [p for p in past_papers if p.year >= min_year]


def find_repeats(
    draft_questions: list[Question],
    past_papers: list[Paper],
    threshold: float = QUESTION_MATCH_THRESHOLD,
    draft_year: int | None = None,
) -> list[RepeatMatch]:
    """Return RepeatMatch entries for draft questions matching recent past questions."""
    past_items = [
        (paper.year, q.q_no, preprocess_question(q.text))
        for paper in _filter_recent_papers(past_papers, draft_year)
        for q in paper.questions
    ]
    if not draft_questions or not past_items:
        return []

    draft_texts = [preprocess_question(q.text) for q in draft_questions]
    past_texts = [item[2] for item in past_items]
    try:
        matrix = TfidfVectorizer(stop_words="english").fit_transform(
            past_texts + draft_texts
        )
    except ValueError:
        return []

    n_past = len(past_texts)
    sim_matrix = cosine_similarity(matrix[n_past:], matrix[:n_past])
    matches: list[RepeatMatch] = []
    for idx, q in enumerate(draft_questions):
        best_idx = int(sim_matrix[idx].argmax())
        best_score = min(1.0, max(0.0, float(sim_matrix[idx][best_idx])))
        if best_score >= threshold:
            matched_year, matched_q_no, _ = past_items[best_idx]
            matches.append(
                RepeatMatch(q.q_no, matched_year, matched_q_no, round(best_score, 4))
            )
    return matches


def overlap_pct(matches: list[RepeatMatch], total_questions: int) -> float:
    """Compute count-based percentage of repeated questions."""
    if total_questions <= 0:
        return 0.0
    return round(len(matches) / total_questions * 100, 2)


def marks_weighted_overlap_pct(
    matches: list[RepeatMatch],
    draft_questions: list[Question],
) -> float:
    """Compute marks-weighted percentage of repeated questions."""
    total_marks = sum(q.marks for q in draft_questions)
    if total_marks <= 0:
        return 0.0
    matched_q_nos = {m.draft_q_no for m in matches}
    repeated_marks = sum(q.marks for q in draft_questions if q.q_no in matched_q_nos)
    return round(repeated_marks / total_marks * 100, 2)


def build_repeat_flags(matches: list[RepeatMatch]) -> list[Flag]:
    """Convert RepeatMatch items into contract Flag objects."""
    return [
        Flag(
            type="REPEAT",
            q_no=m.draft_q_no,
            severity="high" if m.score >= 0.8 else "medium",
            message=f"Matches {m.matched_year} Q{m.matched_q_no} (score {m.score:.2f})",
            evidence={
                "matched_year": m.matched_year,
                "matched_q_no": m.matched_q_no,
                "score": round(m.score, 2),
            },
        )
        for m in matches
    ]
