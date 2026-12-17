# Unit tests for TF-IDF similarity repeat detection and overlap calculations.
# Covers preprocessing, identical/unrelated scores, 20x100 overlap, empty inputs, and 3-yr window.

from audit.similarity import (
    RepeatMatch,
    build_repeat_flags,
    find_repeats,
    marks_weighted_overlap_pct,
    overlap_pct,
    preprocess_question,
)
from parser.models import Paper, Question


def _q(q_no: str, text: str, marks: int = 5) -> Question:
    return Question(q_no=q_no, text=text, marks=marks, unit=1, co=["CO1"], bloom=None)


def _paper(paper_id: str, year: int, questions: list[Question]) -> Paper:
    return Paper(paper_id=paper_id, role="past", year=year, course="CS301", questions=questions)


def test_preprocess_question_strips_markers() -> None:
    raw = "Q1. (a) Define database normalization [5 marks] CO2 Unit 3"
    assert preprocess_question(raw) == "define database normalization"
    assert preprocess_question("1(b) Explain TCP handshake (5) [CO1]") == "explain tcp handshake"


def test_identical_and_unrelated_questions() -> None:
    draft = [
        _q("1", "Q1. Explain Dijkstra shortest path algorithm with example [10]"),
        _q("2", "Q2. Describe photosynthesis biochemical reactions in chloroplasts [5]"),
    ]
    past = [
        _paper(
            "p2024",
            2024,
            [
                _q("4", "4(a) Explain Dijkstra shortest path algorithm with example (10 marks) CO2"),
                _q("5", "Compare operating system process scheduling policies [5]"),
            ],
        )
    ]
    matches = find_repeats(draft, past, draft_year=2026)
    assert len(matches) == 1
    assert matches[0].draft_q_no == "1"
    assert matches[0].score >= 0.99

    all_scores = find_repeats([draft[1]], past, threshold=0.0, draft_year=2026)
    assert len(all_scores) == 1
    assert all_scores[0].score < 0.05


def test_20_draft_vs_100_past_45_pct_overlap() -> None:
    topics = [
        "relational algebra projection selection join operations",
        "binary search tree insertion deletion traversal complexity",
        "virtual memory paging page replacement lru algorithm",
        "tcp congestion control slow start additive increase",
        "lexical analysis finite automata regular expressions",
        "dynamic programming longest common subsequence recurrence",
        "deadlock avoidance banker algorithm resource allocation",
        "hash table collision resolution separate chaining probing",
        "acid transaction atomicity consistency isolation durability",
        "dijkstra shortest path greedy graph algorithm",
    ]
    past_papers: list[Paper] = []
    for p_idx in range(5):
        qs = [
            _q(f"{i+1}", f"Explain {topics[(p_idx * 2 + i) % 10]} variant alpha{p_idx}_{i}")
            for i in range(20)
        ]
        past_papers.append(_paper(f"past_{p_idx}", 2024 - (p_idx % 3), qs))

    # 9 repeated from past_0 (index 0..8) + 11 distinct -> 9/20 = 45.0%
    draft_qs = [
        _q(str(i + 1), f"Explain {topics[i % 10]} variant alpha0_{i}", marks=5)
        for i in range(9)
    ] + [
        _q(str(i + 10), f"Unique quantum cryptography lattice protocol topic{i}", marks=5)
        for i in range(11)
    ]
    matches = find_repeats(draft_qs, past_papers, threshold=0.60, draft_year=2026)
    assert len(matches) == 9
    assert overlap_pct(matches, len(draft_qs)) == 45.0
    assert marks_weighted_overlap_pct(matches, draft_qs) == 45.0


def test_empty_and_stopword_only_inputs() -> None:
    assert find_repeats([], []) == []
    assert find_repeats([_q("1", "What is it")], [_paper("p1", 2024, [_q("1", "Who is there")])]) == []
    assert overlap_pct([], 0) == 0.0
    assert marks_weighted_overlap_pct([], []) == 0.0


def test_three_year_window_filtering() -> None:
    draft = [_q("1", "Explain B-plus tree indexing in database systems")]
    old_paper = _paper("p2021", 2021, [_q("1", "Explain B-plus tree indexing in database systems")])
    future_paper = _paper("p2027", 2027, [_q("1", "Explain B-plus tree indexing in database systems")])
    recent_paper = _paper("p2023", 2023, [_q("2", "Explain B-plus tree indexing in database systems")])

    assert find_repeats(draft, [old_paper, future_paper], draft_year=2026) == []
    matches = find_repeats(draft, [old_paper, recent_paper], draft_year=2026)
    assert len(matches) == 1
    assert matches[0].matched_year == 2023

    # draft_year=None uses max(year) - 3 window
    assert len(find_repeats(draft, [old_paper, recent_paper], draft_year=None)) == 1
    very_old = _paper("p2018", 2018, [_q("1", "Explain B-plus tree indexing in database systems")])
    recent_diff = _paper("p2025", 2025, [_q("1", "Discuss compiler syntax directed translation")])
    assert find_repeats(draft, [very_old, recent_diff], draft_year=None) == []


def test_build_repeat_flags() -> None:
    matches = [
        RepeatMatch("1", 2024, "3", 0.9123),
        RepeatMatch("2", 2023, "5a", 0.654),
    ]
    flags = build_repeat_flags(matches)
    assert len(flags) == 2
    assert flags[0].type == "REPEAT"
    assert flags[0].severity == "high"
    assert flags[0].message == "Matches 2024 Q3 (score 0.91)"
    assert flags[0].evidence == {"matched_year": 2024, "matched_q_no": "3", "score": 0.91}
    assert flags[1].severity == "medium"
