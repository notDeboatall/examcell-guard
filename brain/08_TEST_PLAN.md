# TEST PLAN + FLAWED PAPER

## Golden target (planted flaws; M4 writes the paper + answer key in data/)
| # | Planted flaw | Expected result |
|---|---|---|
| 1 | About 45% of questions copied from one past paper | REPEAT flags, overlap_pct about 45 (+-5 acceptable) |
| 2 | No Unit 4 questions | UNIT_GAP for unit 4, coverage 0% |
| 3 | One question's sub-parts do not add up (5-mark error) | exactly 1 MARK_SUM flag on that q_no |
| 4 | One rote question, e.g. "Define a stack" | bloom = Remember, BLOOM_LOW, a rewrite returned |
Answer key file: `data/answer_key.json` (M4). Tests compare output to it. If the key and my output disagree, STOP and ask. Do not edit the key.

## Pytest layout (small tests, one concern each)
```
tests/test_models.py       contract validation
tests/test_split.py        numbering/marks regex on tiny strings + 3 sample papers
tests/test_similarity.py   identical -> ~1.0, unrelated -> ~0, 45% fixture
tests/test_bloom.py        one test per level + "ambiguous" case
tests/test_gemini_client.py  mock the network; missing key -> AI_UNAVAILABLE
tests/test_api.py          FastAPI TestClient through upload/audit/report
tests/test_flawed_paper.py end-to-end vs answer key (the Day 14 test)
```

## Rules
- Mock Gemini in all tests. Tests must pass offline with no API key.
- Use tiny inline strings for unit tests; use `data/` files only for end-to-end.
- New bug -> first write a failing test, then fix.
- Report in session end: only the pytest summary line, not full output.
