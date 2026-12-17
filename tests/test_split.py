# Unit tests for parser.split and parser.syllabus across inline, PDF, DOCX, and JSON inputs.
# Verifies question splitting, sub-parts, marks, Unit/CO warnings, and syllabus parsing.

import json
from pathlib import Path

import docx
import pymupdf as fitz

from parser.models import PageText
from parser.split import parse_paper, split_questions, split_questions_with_warnings
from parser.syllabus import parse_syllabus


def test_split_inline_formats_and_warnings() -> None:
    text = (
        "Q1. Define a stack and explain push/pop. [5] [Unit 1, CO1]\n"
        "Q2: Find element in A[5] using binary search. (2.5 marks) UNIT-2 CO2\n"
        "Q3 Explain hashing collisions.\n"
        "4) Compare BFS and DFS algorithms. [10 marks] [U3] [CO1, CO2]\n"
    )
    questions, warnings = split_questions_with_warnings(
        [PageText(file="inline.pdf", page=1, text=text)]
    )
    assert len(questions) == 4
    assert questions[0].q_no == "1"
    assert questions[0].marks == 5
    assert questions[0].unit == 1
    assert questions[0].co == ["CO1"]
    assert questions[0].bloom is None
    assert questions[0].source.file == "inline.pdf"
    assert questions[0].source.page == 1

    assert questions[1].marks == 2.5
    assert "A[5]" in questions[1].text
    assert questions[1].unit == 2
    assert questions[1].co == ["CO2"]

    assert questions[2].marks == 0
    assert questions[2].unit is None
    assert questions[2].co == []
    assert any("Q3: missing marks" in w for w in warnings)
    assert any("Q3: missing unit" in w for w in warnings)
    assert any("Q3: missing CO" in w for w in warnings)

    assert questions[3].unit == 3
    assert questions[3].co == ["CO1", "CO2"]


def test_split_subparts_and_mark_summation() -> None:
    text = (
        "Q1. Answer the following: [Unit 2, CO1]\n"
        "(a) Define queue. (5m)\n"
        "(b) Explain circular queue. [5]\n"
        "2(a) Explain merge sort. [6] [Unit 4, CO3]\n"
        "2(b) State its time complexity. [4]\n"
        "3. Attempt all:\n"
        "i. Define graph. [2]\n"
        "ii. Define tree. [3]\n"
    )
    questions = split_questions([PageText(file="sub.pdf", page=2, text=text)])
    assert len(questions) == 3
    assert questions[0].marks == 10
    assert [sp.label for sp in questions[0].sub_parts] == ["a", "b"]
    assert [sp.marks for sp in questions[0].sub_parts] == [5, 5]

    assert questions[1].q_no == "2"
    assert questions[1].marks == 10
    assert questions[1].unit == 4
    assert questions[1].co == ["CO3"]
    assert len(questions[1].sub_parts) == 2

    assert questions[2].marks == 5
    assert [sp.label for sp in questions[2].sub_parts] == ["i", "ii"]


def test_three_sample_papers_accuracy(tmp_path: Path) -> None:
    paper_one = [
        PageText(
            file="p1.pdf",
            page=1,
            text=(
                "PART A\n"
                "Q1. Define linked list. [2] [Unit 1, CO1]\n"
                "Q2. Explain doubly linked list. [5] [Unit 1, CO1]\n"
                "OR\n"
                "Q3. Explain circular linked list. [5] [Unit 1, CO1]\n"
                "Q4. Construct a BST for 10, 5, 15. [8] [Unit 2, CO2]\n"
                "Q5. Explain Dijkstra's algorithm. [10] [Unit 3, CO3]\n"
            ),
        )
    ]
    paper_two = [
        PageText(
            file="p2.pdf",
            page=1,
            text=(
                "1(a) Define relation. [4] [U1, CO1]\n"
                "1(b) Prove equivalence relation properties. [6] [U1, CO1]\n"
                "2. Explain pigeonhole principle. (10 marks) [U2, CO2]\n"
                "3. Solve recurrence relation T(n)=2T(n/2)+n. [10] [U3, CO3]\n"
            ),
        ),
        PageText(
            file="p2.pdf",
            page=2,
            text=(
                "4. Define Eulerian path with example. [10] [U4, CO4]\n"
                "5. Explain chromatic number of a graph. [10] [U5, CO5]\n"
            ),
        ),
    ]
    pdf_path = tmp_path / "p3.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "Q1. Define normalization. [5] [Unit 1, CO1]\n"
        "Q2. Explain BCNF with example. [10] [Unit 2, CO2]\n"
        "Q3. Compare B+ tree and hashing. [10] [Unit 3, CO3]\n"
        "Q4. Explain two-phase locking. [10] [Unit 4, CO4]\n",
    )
    doc.save(str(pdf_path))
    doc.close()

    q1 = split_questions(paper_one)
    q2 = split_questions(paper_two)
    p3 = parse_paper(pdf_path, paper_id="p3", role="draft", year=2025, course="DBMS")

    assert len(q1) == 5 and all(q.marks > 0 for q in q1)
    assert len(q2) == 5 and q2[3].source.page == 2 and q2[4].source.page == 2
    assert len(p3.questions) == 4 and p3.warnings == []
    assert sum(len(x) for x in (q1, q2, p3.questions)) == 14


def test_parse_syllabus_json_txt_and_docx(tmp_path: Path) -> None:
    json_path = tmp_path / "syllabus.json"
    json_path.write_text(
        json.dumps(
            {
                "course": "Data Structures",
                "units": [{"unit": 1, "title": "Arrays", "weightage_pct": 20}],
                "cos": [{"co": "CO1", "text": "Understand arrays", "units": [1]}],
            }
        ),
        encoding="utf-8",
    )
    s_json = parse_syllabus(json_path)
    assert s_json.course == "Data Structures"
    assert s_json.units[0].weightage_pct == 20

    txt_path = tmp_path / "syllabus.txt"
    txt_path.write_text(
        "Course: Algorithms\n"
        "Unit 1: Asymptotic Analysis (25%)\n"
        "Unit 2 - Divide and Conquer\n"
        "CO1: Analyze algorithm complexity [Unit 1, Unit 2]\n"
        "CO2 - Design greedy solutions\n",
        encoding="utf-8",
    )
    s_txt = parse_syllabus(txt_path)
    assert s_txt.course == "Algorithms"
    assert s_txt.units[0].weightage_pct == 25
    assert s_txt.units[1].weightage_pct is None
    assert s_txt.cos[0].units == [1, 2]
    assert s_txt.cos[1].units == []

    docx_path = tmp_path / "syllabus.docx"
    document = docx.Document()
    document.add_paragraph("Unit 1: Stacks and Queues (30%)")
    document.add_paragraph("CO1: Implement linear structures [U1]")
    document.save(str(docx_path))
    s_docx = parse_syllabus(docx_path, course="DS")
    assert s_docx.course == "DS"
    assert s_docx.units[0].title == "Stacks and Queues"
    assert s_docx.cos[0].units == [1]
