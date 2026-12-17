# Extracts plain page-by-page text from PDF and DOCX exam files.
# Produces PageText records while rejecting missing, corrupt, or unsupported files.

from pathlib import Path

import docx
from docx.table import Table
from docx.text.paragraph import Paragraph
import pymupdf as fitz

from parser.models import PageText


def _table_lines(table: Table) -> list[str]:
    """Convert each DOCX table row into a single space-joined line."""
    rows_text: list[str] = []
    for row in table.rows:
        seen_tc: set[int] = set()
        cells: list[str] = []
        for cell in row.cells:
            tc_id = id(cell._tc)
            if tc_id in seen_tc:
                continue
            seen_tc.add(tc_id)
            cell_text = "\n".join(
                p.text.strip() for p in cell.paragraphs if p.text.strip()
            )
            if cell_text:
                cells.append(cell_text)
        if cells:
            rows_text.append(" ".join(cells))
    return rows_text


def _extract_docx(file_path: Path) -> list[PageText]:
    """Extract ordered paragraphs and table cell text from a DOCX file."""
    try:
        document = docx.Document(str(file_path))
    except Exception as exc:
        raise ValueError(f"Unreadable DOCX file: {file_path.name}") from exc

    lines: list[str] = []
    for child in document.element.body:
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            text = Paragraph(child, document).text.strip()
            if text:
                lines.append(text)
        elif tag == "tbl":
            lines.extend(_table_lines(Table(child, document)))
    return [PageText(file=file_path.name, page=1, text="\n".join(lines))]


def _extract_pdf(file_path: Path) -> list[PageText]:
    """Extract one PageText record per page from a PDF using PyMuPDF."""
    try:
        with fitz.open(str(file_path)) as doc:
            if doc.page_count == 0:
                raise ValueError(f"Empty or unreadable PDF: {file_path.name}")
            return [
                PageText(
                    file=file_path.name,
                    page=idx + 1,
                    text=doc.load_page(idx).get_text("text"),
                )
                for idx in range(doc.page_count)
            ]
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Unreadable PDF file: {file_path.name}") from exc


def extract_text(path: str | Path) -> list[PageText]:
    """Extract page text from a .pdf or .docx file, raising ValueError on failure."""
    file_path = Path(path)
    if not file_path.exists() or not file_path.is_file():
        raise ValueError(f"File not found: {file_path}")

    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf(file_path)
    if suffix == ".docx":
        return _extract_docx(file_path)
    raise ValueError(f"Unsupported file extension: {suffix or '<none>'}")
