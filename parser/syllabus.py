# Parses course syllabi from JSON, TXT, PDF, or DOCX files into Syllabus models.
# Extracts Unit titles with optional weightages and CO-to-Unit mappings.

import json
from pathlib import Path
import re

from pydantic import ValidationError

from parser.extract import extract_text
from parser.models import Number, Syllabus, SyllabusCO, SyllabusUnit

_UNIT_RE = re.compile(r"^(?:unit|u)\s*[-:]?\s*(\d+)\s*[:\-–.]\s*(.+)$", re.I)
_CO_RE = re.compile(r"^CO\s*[-]?\s*(\d+)\s*[:\-–.]\s*(.+)$", re.I)
_COURSE_RE = re.compile(r"^course(?:\s+name|\s+title)?\s*[:\-–]\s*(.+)$", re.I)
_WEIGHT_BRACKET_RE = re.compile(
    r"[\[(]\s*(?:weightage\s*[:=]?\s*)?(\d+(?:\.\d+)?)\s*%\s*[\])]", re.I
)
_WEIGHT_TAIL_RE = re.compile(
    r"(?:[-,]\s*)?(?:weightage\s*[:=]?\s*)?(\d+(?:\.\d+)?)\s*%\s*$", re.I
)
_CO_UNITS_RE = re.compile(
    r"([\[(]\s*(?:units?|u)\s*[-:]?\s*\d+[^\]\)]*[\])])\s*$", re.I
)


def _to_number(raw: str) -> Number:
    val = float(raw)
    return int(val) if val.is_integer() else val


def _parse_unit_line(line: str) -> SyllabusUnit | None:
    match = _UNIT_RE.match(line)
    if not match:
        return None
    unit_num = int(match.group(1))
    rest = match.group(2).strip()
    weightage: Number | None = None

    if w_match := _WEIGHT_BRACKET_RE.search(rest):
        weightage = _to_number(w_match.group(1))
        rest = _WEIGHT_BRACKET_RE.sub("", rest)
    elif w_match := _WEIGHT_TAIL_RE.search(rest):
        weightage = _to_number(w_match.group(1))
        rest = _WEIGHT_TAIL_RE.sub("", rest)

    title = re.sub(r"\s{2,}", " ", rest).strip(" -–,:")
    return SyllabusUnit(unit=unit_num, title=title, weightage_pct=weightage)


def _parse_co_line(line: str) -> SyllabusCO | None:
    match = _CO_RE.match(line)
    if not match:
        return None
    co_code = f"CO{int(match.group(1))}"
    rest = match.group(2).strip()
    units: list[int] = []

    if u_match := _CO_UNITS_RE.search(rest):
        for raw_num in re.findall(r"\d+", u_match.group(1)):
            num = int(raw_num)
            if num not in units:
                units.append(num)
        rest = rest[: u_match.start()].strip()

    return SyllabusCO(co=co_code, text=rest, units=units)


def _parse_json_syllabus(file_path: Path, course: str) -> Syllabus:
    try:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        syllabus = Syllabus.model_validate(payload)
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        raise ValueError(f"Invalid syllabus JSON: {file_path.name}") from exc
    if course and not syllabus.course:
        return syllabus.model_copy(update={"course": course})
    return syllabus


def _load_text_lines(file_path: Path) -> list[str]:
    suffix = file_path.suffix.lower()
    if suffix == ".txt":
        try:
            text = file_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ValueError(f"Unreadable syllabus file: {file_path.name}") from exc
        return text.splitlines()
    if suffix in {".pdf", ".docx"}:
        pages = extract_text(file_path)
        return "\n".join(page.text for page in pages).splitlines()
    raise ValueError(f"Unsupported syllabus extension: {suffix or '<none>'}")


def parse_syllabus(path: str | Path, course: str = "") -> Syllabus:
    """Parse a .json, .txt, .pdf, or .docx syllabus file into a Syllabus model."""
    file_path = Path(path)
    if not file_path.exists() or not file_path.is_file():
        raise ValueError(f"Syllabus file not found: {file_path}")

    if file_path.suffix.lower() == ".json":
        return _parse_json_syllabus(file_path, course.strip())

    units: list[SyllabusUnit] = []
    cos: list[SyllabusCO] = []
    detected_course = course.strip()

    for raw_line in _load_text_lines(file_path):
        line = raw_line.strip()
        if not line:
            continue
        if not detected_course and (cm := _COURSE_RE.match(line)):
            detected_course = cm.group(1).strip()
        elif unit := _parse_unit_line(line):
            units.append(unit)
        elif co := _parse_co_line(line):
            cos.append(co)

    return Syllabus(
        course=detected_course or file_path.stem,
        units=units,
        cos=cos,
    )
