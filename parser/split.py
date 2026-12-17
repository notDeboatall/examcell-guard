# Splits extracted page text into structured Question records with sub-parts and warnings.
# Parses numbering, marks, printed Unit/CO tags, and provides a parse_paper helper.

from dataclasses import dataclass, field
from pathlib import Path
import re

from parser.extract import extract_text
from parser.models import Number, PageText, Paper, Question, Source, SubPart

_COMBINED_RE = re.compile(r"^(?:[Qq]\.?\s*)?(\d{1,2})\s*\.?\s*\(([a-h]|[ivx]{1,4})\)\s*(.*)$")
_QUESTION_RE = re.compile(
    r"^(?:(?:[Qq]uestion|[Qq])\.?\s*(\d{1,2})\s*(?:[.:)-]|\s+(?=\S))|(\d{1,2})\s*[.)]\s+)(.*)$"
)
_SUBPART_RE = re.compile(r"^(?:\(([a-h]|[ivx]{1,4})\)\s*|([a-h]|[ivx]{1,4})[.)]\s+)(.*)$")
_SECTION_RE = re.compile(r"^(?:or|(?:part|section)\s*[-:]?\s*[a-z0-9]{1,3}(?:\s*\([^)]*\))?)$", re.I)
_META_TOKEN = r"(?:\d+(?:\.\d+)?(?:\s*(?:marks?|m))?|unit\s*[-:]?\s*\d+|u\s*[-]?\s*\d+|co\s*[-]?\s*\d+)"
_META_BRACKET_RE = re.compile(rf"(?<!\w)\[\s*{_META_TOKEN}(?:\s*[,;/\-]\s*{_META_TOKEN})*\s*\]", re.I)
_META_PAREN_RE = re.compile(
    rf"(?<!\w)\(\s*(?:\d+(?:\.\d+)?\s*(?:marks?|m)|"
    rf"(?:unit\s*[-:]?\s*\d+|u\s*[-]?\s*\d+|co\s*[-]?\s*\d+)(?:\s*[,;/\-]\s*{_META_TOKEN})*)\s*\)",
    re.I,
)


@dataclass
class _DraftSubPart:
    label: str
    lines: list[str] = field(default_factory=list)


@dataclass
class _DraftQuestion:
    q_no: str
    source: Source
    lines: list[str] = field(default_factory=list)
    sub_parts: list[_DraftSubPart] = field(default_factory=list)


def _to_number(raw: str) -> Number:
    val = float(raw)
    return int(val) if val.is_integer() else val


def _extract_marks(text: str) -> Number | None:
    explicit = re.findall(
        r"(?<!\w)[\[(]\s*(\d+(?:\.\d+)?)\s*(?:marks?|m)\s*[\])]", text, re.I
    )
    if explicit:
        return _to_number(explicit[-1])
    bracketed = re.findall(r"(?<!\w)\[\s*(\d+(?:\.\d+)?)\s*\]", text)
    if bracketed:
        return _to_number(bracketed[-1])
    trailing = re.search(r"(?<!\w)\(\s*(\d+(?:\.\d+)?)\s*\)\s*$", text)
    return _to_number(trailing.group(1)) if trailing else None


def _extract_unit(text: str) -> int | None:
    match = re.search(r"\bunit\s*[-:]?\s*(\d+)\b", text, re.I)
    if not match:
        match = re.search(r"(?:(?<=\[)|(?<=\()|\b)u\s*[-]?\s*(\d+)\b", text, re.I)
    return int(match.group(1)) if match else None


def _extract_cos(text: str) -> list[str]:
    seen: list[str] = []
    for num in re.findall(r"\bCO\s*[-]?\s*(\d+)\b", text, re.I):
        tag = f"CO{int(num)}"
        if tag not in seen:
            seen.append(tag)
    return seen


def _strip_metadata(text: str) -> str:
    cleaned = _META_BRACKET_RE.sub("", text)
    cleaned = _META_PAREN_RE.sub("", cleaned)
    cleaned = re.sub(r"(?<!\w)\(\s*\d+(?:\.\d+)?\s*\)\s*$", "", cleaned)
    cleaned = re.sub(
        r"(?:[\s,;]+(?:unit\s*[-:]?\s*\d+|u\s*[-]?\s*\d+|co\s*[-]?\s*\d+))+\s*$",
        "", cleaned, flags=re.I,
    )
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def _build_sub_parts(
    draft_parts: list[_DraftSubPart], unit: int | None, cos: list[str]
) -> tuple[list[SubPart], int | None, list[str]]:
    sub_parts: list[SubPart] = []
    for sp in draft_parts:
        sp_raw = " ".join(sp.lines).strip()
        sp_marks = _extract_marks(sp_raw)
        if unit is None:
            unit = _extract_unit(sp_raw)
        for tag in _extract_cos(sp_raw):
            if tag not in cos:
                cos.append(tag)
        sub_parts.append(SubPart(label=sp.label, text=_strip_metadata(sp_raw), marks=0 if sp_marks is None else sp_marks))
    return sub_parts, unit, cos


def _finalize_question(draft: _DraftQuestion) -> tuple[Question, list[str]]:
    warnings: list[str] = []
    parent_raw = " ".join(draft.lines).strip()
    marks = _extract_marks(parent_raw)
    sub_parts, unit, cos = _build_sub_parts(draft.sub_parts, _extract_unit(parent_raw), _extract_cos(parent_raw))
    if marks is None:
        sub_total = sum(sp.marks for sp in sub_parts)
        if sub_parts and sub_total > 0:
            marks = _to_number(str(sub_total))
        else:
            marks = 0
            warnings.append(f"Q{draft.q_no}: missing marks; defaulted to 0")
    if unit is None:
        warnings.append(f"Q{draft.q_no}: missing unit tag")
    if not cos:
        warnings.append(f"Q{draft.q_no}: missing CO tag")

    q_text = _strip_metadata(parent_raw)
    if not q_text and sub_parts:
        q_text = " ".join(f"({sp.label}) {sp.text}" for sp in sub_parts if sp.text).strip()
    question = Question(
        q_no=draft.q_no, text=q_text, marks=marks, unit=unit, co=cos,
        bloom=None, sub_parts=sub_parts, source=draft.source,
    )
    return question, warnings


def _add_subpart(draft: _DraftQuestion, text: str) -> bool:
    if not (sm := _SUBPART_RE.match(text)):
        return False
    label = sm.group(1) or sm.group(2)
    sub_rest = sm.group(3).strip()
    draft.sub_parts.append(_DraftSubPart(label, [sub_rest] if sub_rest else []))
    return True


def _feed_line(line: str, page: PageText, drafts: list[_DraftQuestion]) -> None:
    stripped = line.strip()
    if not stripped or _SECTION_RE.match(stripped):
        return
    if m := _COMBINED_RE.match(stripped):
        q_no, label, rest = m.group(1), m.group(2), m.group(3).strip()
        if not drafts or drafts[-1].q_no != q_no:
            drafts.append(_DraftQuestion(q_no, Source(file=page.file, page=page.page)))
        drafts[-1].sub_parts.append(_DraftSubPart(label, [rest] if rest else []))
        return
    if m := _QUESTION_RE.match(stripped):
        q_no, rest = m.group(1) or m.group(2), m.group(3).strip()
        draft = _DraftQuestion(q_no, Source(file=page.file, page=page.page))
        if not _add_subpart(draft, rest) and rest:
            draft.lines.append(rest)
        drafts.append(draft)
        return
    if drafts and _add_subpart(drafts[-1], stripped):
        return
    if drafts:
        target = drafts[-1].sub_parts[-1].lines if drafts[-1].sub_parts else drafts[-1].lines
        target.append(stripped)


def split_questions_with_warnings(
    pages: list[PageText],
) -> tuple[list[Question], list[str]]:
    """Split extracted pages into Question models and parser warning strings."""
    drafts: list[_DraftQuestion] = []
    for page in pages:
        for line in page.text.splitlines():
            _feed_line(line, page, drafts)

    questions: list[Question] = []
    warnings: list[str] = []
    for draft in drafts:
        question, q_warnings = _finalize_question(draft)
        questions.append(question)
        warnings.extend(q_warnings)
    return questions, warnings


def split_questions(pages: list[PageText]) -> list[Question]:
    """Split extracted pages into Question models (dropping warnings)."""
    questions, _ = split_questions_with_warnings(pages)
    return questions


def parse_paper(
    path: str | Path, paper_id: str, role: str, year: int, course: str
) -> Paper:
    """Extract and parse a PDF/DOCX exam file into a validated Paper model."""
    pages = extract_text(path)
    questions, warnings = split_questions_with_warnings(pages)
    return Paper(
        paper_id=paper_id,
        role=role,
        year=year,
        course=course,
        questions=questions,
        warnings=warnings,
    )
