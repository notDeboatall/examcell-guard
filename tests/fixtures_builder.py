# Builds synthetic PDF, DOCX, syllabus, and answer-key fixtures inside tests/fixtures/.
# Never writes to data/; provides ensure_fixtures() for offline unit and end-to-end tests.

import json
from pathlib import Path

from docx import Document
import pymupdf as fitz

from parser.models import Syllabus

DEFAULT_FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

_SYLLABUS_DATA = {
    "course": "Data Structures",
    "units": [
        {"unit": 1, "title": "Stacks and Queues", "weightage_pct": 20},
        {"unit": 2, "title": "Linked Lists and Applications", "weightage_pct": 20},
        {"unit": 3, "title": "Trees and Binary Search Trees", "weightage_pct": 20},
        {"unit": 4, "title": "Graphs and Graph Algorithms", "weightage_pct": 20},
        {"unit": 5, "title": "Sorting, Searching and Hashing", "weightage_pct": 20},
    ],
    "cos": [
        {"co": "CO1", "text": "Understand linear data structures and memory representation.", "units": [1, 2]},
        {"co": "CO2", "text": "Apply linked and tree structures to hierarchical problems.", "units": [2, 3]},
        {"co": "CO3", "text": "Analyze graph algorithms and traversal strategies.", "units": [4]},
        {"co": "CO4", "text": "Evaluate sorting, searching, and hashing techniques.", "units": [5]},
    ],
}

_PAST_2024_LINES = [
    "Q1. Define a stack. [Unit 1] [CO1] [5]",
    "Q2. Explain the working of a circular queue with an array representation. [Unit 1] [CO1] [8]",
    "Q3. Implement insertion and deletion operations on a doubly linked list. [Unit 2] [CO1] [10]",
    "Q4. What is a singly linked list? List two applications of linked lists. [Unit 2] [CO2] [5]",
    "Q5. Describe inorder, preorder, and postorder traversal of a binary tree. [Unit 3] [CO2] [8]",
    "Q6. Construct an AVL tree by inserting keys 10, 20, 30, 40, and 50. [Unit 3] [CO2] [10]",
    "Q7. Differentiate between BFS and DFS graph traversal algorithms. [Unit 4] [CO3] [8]",
    "Q8. Apply Dijkstra's algorithm to find the shortest path from source vertex A. [Unit 4] [CO3] [10]",
    "Q9. State the time complexity of merge sort and quick sort in worst case. [Unit 5] [CO4] [6]",
    "Q10. Design a hash table using linear probing for a given key sequence. [Unit 5] [CO4] [10]",
]

_PAST_2023_LINES = [
    "Q1. Illustrate infix to postfix expression conversion using an auxiliary stack. [Unit 1] [CO1] [8]",
    "Q2. Compare array-based and pointer-based implementations of a priority queue. [Unit 1] [CO1] [6]",
    "Q3. Write a program to reverse a singly linked list iteratively. [Unit 2] [CO1] [8]",
    "Q4. Examine how polynomial addition is represented using linked nodes. [Unit 2] [CO2] [6]",
    "Q5. Analyze the height balance property of Red-Black trees. [Unit 3] [CO2] [10]",
    "Q6. Find the minimum spanning tree of a weighted network using Kruskal's method. [Unit 4] [CO3] [10]",
    "Q7. Evaluate adjacency matrix versus adjacency list storage for sparse networks. [Unit 4] [CO3] [8]",
    "Q8. Summarize collision resolution via separate chaining in dynamic dictionaries. [Unit 5] [CO4] [6]",
]

_FLAWED_DRAFT_LINES = [
    "Q1. Define a stack. [Unit 1] [CO1] [5]",
    "Q2. Explain the working of a circular queue with an array representation. [Unit 1] [CO1] [8]",
    "Q3. Answer both sub-parts on deque operations: [Unit 1] [CO1] [10]",
    "(a) State the applications of a double-ended queue. [3]",
    "(b) List the differences between input-restricted and output-restricted deques. [2]",
    "Q4. What is a singly linked list? List two applications of linked lists. [Unit 2] [CO2] [5]",
    "Q5. Describe inorder, preorder, and postorder traversal of a binary tree. [Unit 3] [CO2] [8]",
    "Q6. Name the pointer fields required in a circular doubly linked list node. [Unit 2] [CO1] [4]",
    "Q7. Summarize the properties of a complete binary tree and a strict binary tree. [Unit 3] [CO2] [6]",
    "Q8. Recall the steps to delete a leaf node from a binary search tree. [Unit 3] [CO2] [6]",
    "Q9. State the time complexity of merge sort and quick sort in worst case. [Unit 5] [CO4] [6]",
    "Q10. Identify the role of a load factor in open addressing hash tables. [Unit 5] [CO4] [6]",
    "Q11. Implement binary search on a sorted integer array and trace one example. [Unit 5] [CO4] [10]",
]

_ANSWER_KEY = {
    "course": "Data Structures",
    "draft_file": "flawed_draft.pdf",
    "past_files": ["past_2024.pdf", "past_2023.docx"],
    "total_questions": 11,
    "expected": {
        "overlap_pct_target": 45.45,
        "overlap_pct_tolerance": 5.0,
        "repeat_count": 5,
        "repeat_q_nos": ["1", "2", "4", "5", "9"],
        "unit_gap_units": [4],
        "unit_4_coverage_pct": 0.0,
        "mark_errors": 1,
        "mark_sum_q_nos": ["3"],
        "mark_sum_expected": 10,
        "mark_sum_actual": 5,
        "bloom_low_triggered": True,
        "rote_question_q_no": "1",
        "rote_question_text": "Define a stack.",
        "rote_question_bloom": "Remember",
        "rote_rewrite_target_bloom": "Create",
    },
}

_SAMPLE_SPLIT_1 = [
    "Q1. Define an array. [Unit 1] [CO1] [4]",
    "Q2. Explain stack overflow and underflow. [Unit 1] [CO1] [6]",
    "Q3. Design a priority queue using heaps. [Unit 3] [CO2] [10]",
]
_SAMPLE_SPLIT_2 = [
    "Q1. Describe binary search trees. [Unit 3] [CO2] [10]",
    "(a) Define leaf node. [4]",
    "(b) Trace insertion of key 25. [6]",
]
_SAMPLE_SPLIT_3 = [
    "1. List graph representations. [Unit 4] [CO3] [5]",
    "2. Compare BFS and DFS traversal. [Unit 4] [CO3] [10]",
]


def _write_pdf(path: Path, title: str, lines: list[str]) -> None:
    """Render an exam paper title and question lines into a clean multi-page PDF."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_textbox(fitz.Rect(50, 40, 545, 72), title, fontsize=13, fontname="helv")
    y = 80
    for line in lines:
        if y > 745:
            page = doc.new_page(width=595, height=842)
            y = 50
        page.insert_textbox(fitz.Rect(50, y, 545, y + 48), line, fontsize=11, fontname="helv")
        y += 48
    doc.save(str(path))
    doc.close()


def _write_docx(path: Path, title: str, lines: list[str]) -> None:
    """Write an exam paper title and question paragraphs into a DOCX document."""
    doc = Document()
    doc.add_heading(title, level=1)
    for line in lines:
        doc.add_paragraph(line)
    doc.save(str(path))


def ensure_fixtures(base_dir: Path | None = None) -> dict[str, Path]:
    """Generate all synthetic fixture files under base_dir and return their paths."""
    out_dir = Path(base_dir) if base_dir is not None else DEFAULT_FIXTURES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    syllabus = Syllabus.model_validate(_SYLLABUS_DATA)
    paths = {
        "syllabus": out_dir / "syllabus.json",
        "past_2024": out_dir / "past_2024.pdf",
        "past_2023": out_dir / "past_2023.docx",
        "flawed_draft": out_dir / "flawed_draft.pdf",
        "answer_key": out_dir / "answer_key.json",
        "sample_split_1": out_dir / "sample_split_1.pdf",
        "sample_split_2": out_dir / "sample_split_2.docx",
        "sample_split_3": out_dir / "sample_split_3.pdf",
    }
    paths["syllabus"].write_text(syllabus.model_dump_json(indent=2), encoding="utf-8")
    paths["answer_key"].write_text(json.dumps(_ANSWER_KEY, indent=2), encoding="utf-8")
    _write_pdf(paths["past_2024"], "Data Structures - Past Exam 2024", _PAST_2024_LINES)
    _write_docx(paths["past_2023"], "Data Structures - Past Exam 2023", _PAST_2023_LINES)
    _write_pdf(paths["flawed_draft"], "Data Structures - Draft Exam 2025", _FLAWED_DRAFT_LINES)
    _write_pdf(paths["sample_split_1"], "Sample Paper 1", _SAMPLE_SPLIT_1)
    _write_docx(paths["sample_split_2"], "Sample Paper 2", _SAMPLE_SPLIT_2)
    _write_pdf(paths["sample_split_3"], "Sample Paper 3", _SAMPLE_SPLIT_3)
    return paths
