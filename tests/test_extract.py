# Unit tests for parser.extract covering PDF, DOCX tables/paragraphs, and errors.
# Uses temporary files generated via PyMuPDF and python-docx in pytest tmp_path.

from pathlib import Path

import docx
import pymupdf as fitz
import pytest

from parser.extract import extract_text


def _make_pdf(path: Path, pages_text: list[str]) -> Path:
    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()
    return path


def _make_docx(path: Path) -> Path:
    document = docx.Document()
    document.add_paragraph("Q1. Define a binary search tree. [5] [Unit 1, CO1]")
    table = document.add_table(rows=2, cols=3)
    table.cell(0, 0).text = "Q2."
    table.cell(0, 1).text = "Explain AVL rotations."
    table.cell(0, 2).text = "(10 marks) [Unit 2, CO2]"
    table.cell(1, 0).text = "Q3."
    table.cell(1, 1).text = "Compare BFS and DFS."
    table.cell(1, 2).text = "[5m] [U3, CO2]"
    document.save(str(path))
    return path


def test_extract_pdf_multipage(tmp_path: Path) -> None:
    pdf_path = _make_pdf(
        tmp_path / "sample.pdf",
        ["Q1. Explain stack. [5]", "Q2. Explain queue. [5]"],
    )
    pages = extract_text(pdf_path)

    assert len(pages) == 2
    assert pages[0].file == "sample.pdf"
    assert pages[0].page == 1
    assert "Explain stack" in pages[0].text
    assert pages[1].page == 2
    assert "Explain queue" in pages[1].text


def test_extract_docx_paragraphs_and_tables(tmp_path: Path) -> None:
    docx_path = _make_docx(tmp_path / "exam.docx")
    pages = extract_text(docx_path)

    assert len(pages) == 1
    assert pages[0].file == "exam.docx"
    assert pages[0].page == 1
    assert "binary search tree" in pages[0].text
    assert "Q2. Explain AVL rotations. (10 marks) [Unit 2, CO2]" in pages[0].text
    assert "Q3. Compare BFS and DFS. [5m] [U3, CO2]" in pages[0].text


def test_extract_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not found"):
        extract_text(tmp_path / "does_not_exist.pdf")


def test_extract_unsupported_extension_raises(tmp_path: Path) -> None:
    txt_path = tmp_path / "notes.txt"
    txt_path.write_text("Q1. Hello", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported"):
        extract_text(txt_path)


def test_extract_corrupt_pdf_and_docx_raise(tmp_path: Path) -> None:
    bad_pdf = tmp_path / "bad.pdf"
    bad_pdf.write_bytes(b"not a valid pdf")
    with pytest.raises(ValueError, match="PDF"):
        extract_text(bad_pdf)

    bad_docx = tmp_path / "bad.docx"
    bad_docx.write_bytes(b"not a valid docx")
    with pytest.raises(ValueError, match="DOCX"):
        extract_text(bad_docx)
