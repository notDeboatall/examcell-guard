# Pydantic models for the ExamCell-Guard data contract (brain/02_CONTRACT.md).
# Single source of truth for Question, Paper, Syllabus, Report, and API schemas.

from typing import Any, Literal
from pydantic import BaseModel, Field, StrictFloat, StrictInt

BloomLevel = Literal[
    "Remember",
    "Understand",
    "Apply",
    "Analyze",
    "Evaluate",
    "Create",
]
FlagType = Literal[
    "REPEAT",
    "MARK_SUM",
    "UNIT_GAP",
    "CO_GAP",
    "BLOOM_LOW",
    "PARSE_WARNING",
]
Severity = Literal["low", "medium", "high"]
ErrorCode = Literal["BAD_FILE", "NOT_FOUND", "PARSE_FAILED", "AI_UNAVAILABLE"]
Number = StrictInt | StrictFloat


class PageText(BaseModel):
    """Extracted plain text for a single document page or section."""

    file: str
    page: int
    text: str


class SubPart(BaseModel):
    """Sub-question item used for mark-sum verification."""

    label: str
    text: str
    marks: Number


class Source(BaseModel):
    """Origin file and page number for split-view UI linking."""

    file: str
    page: int


class Question(BaseModel):
    """Parsed exam question matching FROZEN and PROPOSED contract fields."""

    q_no: str
    text: str
    marks: Number
    unit: int | None
    co: list[str]
    bloom: BloomLevel | None
    sub_parts: list[SubPart] = Field(default_factory=list)
    source: Source | None = None


class Paper(BaseModel):
    """Parsed exam paper containing metadata, questions, and parser warnings."""

    paper_id: str
    role: Literal["draft", "past"]
    year: int
    course: str
    questions: list[Question]
    warnings: list[str] = Field(default_factory=list)


class SyllabusUnit(BaseModel):
    """Single syllabus unit entry with optional target weightage."""

    unit: int
    title: str
    weightage_pct: Number | None = None


class SyllabusCO(BaseModel):
    """Course Outcome mapping to syllabus unit numbers."""

    co: str
    text: str
    units: list[int]


class Syllabus(BaseModel):
    """Parsed course syllabus with units and Course Outcomes."""

    course: str
    units: list[SyllabusUnit]
    cos: list[SyllabusCO]


class Scorecard(BaseModel):
    """Summary metrics reported for an audited draft exam paper."""

    overlap_pct: float
    mark_errors: int
    unit_coverage_pct: dict[str, float]
    co_coverage_pct: dict[str, float]
    bloom_distribution_pct: dict[str, float]


class Flag(BaseModel):
    """Single compliance issue with evidence for explainability."""

    type: FlagType
    q_no: str
    severity: Severity
    message: str
    evidence: dict[str, Any] = Field(default_factory=dict)


class Rewrite(BaseModel):
    """Suggested higher-Bloom rewrite for a flagged or rote question."""

    q_no: str
    original: str
    suggested: str
    target_bloom: BloomLevel
    note: str | None = None


class Report(BaseModel):
    """Full compliance report returned by GET /report/{paper_id}."""

    paper_id: str
    scorecard: Scorecard
    flags: list[Flag] = Field(default_factory=list)
    rewrites: list[Rewrite] = Field(default_factory=list)


class UploadResponse(BaseModel):
    """Response payload for POST /upload."""

    paper_id: str
    warnings: list[str] = Field(default_factory=list)


class AuditResponse(BaseModel):
    """Response payload for POST /audit/{paper_id}."""

    paper_id: str
    status: Literal["done", "failed"]
    error: str | None = None


class ErrorDetail(BaseModel):
    """Structured error body matching brain/02_CONTRACT.md."""

    code: ErrorCode
    message: str


class ErrorResponse(BaseModel):
    """Top-level error wrapper for HTTP error responses."""

    error: ErrorDetail
