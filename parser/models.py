# Pydantic models for the ExamCell-Guard data contract (brain/02_CONTRACT.md).
# Single source of truth for Question, SubPart, Source, Paper, and Syllabus schemas.

from typing import Literal
from pydantic import BaseModel, Field, StrictFloat, StrictInt

BloomLevel = Literal[
    "Remember",
    "Understand",
    "Apply",
    "Analyze",
    "Evaluate",
    "Create",
]
Number = StrictInt | StrictFloat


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
