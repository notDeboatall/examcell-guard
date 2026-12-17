# STATE (update at the end of EVERY session; agent reads only the top block)

## CURRENT (keep this block under 20 lines, overwrite each time)
- Date: 2026-12-17
- Phase: 2 (build complete on feat/full-backend)
- Last done: B3-B10, A1-A5, ALL + marks/coverage/SQLite store (end-to-end backend + AI + FastAPI + golden flawed paper tests)
- In progress: none
- Next step: Set GEMINI_API_KEY & GEMINI_MODEL in .env for live AI, merge feat/full-backend PR, and connect M3 Next.js + M4 data/answer_key.json
- Blockers: none (offline tests mock Gemini; synthetic fixtures live in tests/fixtures/ leaving data/ untouched for M4)
- Tests: `venv\Scripts\python.exe -m pytest -q` -> `61 passed in 3.58s`
- Contract status: PROPOSED, team message sent/ to be sent 2026-12-17; freeze after replies or deadline. sub_parts/source are optional fields.

## TASK BOARD (status: TODO / DOING / DONE / BLOCKED)
| ID | Task | Status | Notes |
|---|---|---|---|
| B0 | Send contract msg, then freeze | DOING | do not block B1/B2 on it |
| B1 | Repo + venv + pytest | DONE | Windows/PowerShell, Python 3.12.10; run tests with venv\Scripts\python.exe -m pytest -q |
| B2 | Pydantic models | DONE | parser/models.py + tests/test_models.py on feat/b2-models |
| B3 | extract_text PDF/DOCX | DONE | parser/extract.py (pymupdf + python-docx) |
| B4 | split_questions | DONE | parser/split.py + parser/syllabus.py |
| B5 | TF-IDF find_repeats | DONE | audit/similarity.py |
| A1 | Bloom verb rules | DONE | audit/bloom.py |
| A2 | Gemini basics script | DONE | google-genai 3.11.1 installed + verified |
| B6 | Parser -> clean JSON | DONE | parse_paper + parse_syllabus validated |
| B7 | overlap_pct + REPEAT flags | DONE | audit/similarity.py + audit/marks.py + audit/coverage.py |
| A3 | gemini_client wrapper | DONE | audit/gemini_client.py (sole google.genai import, AI_UNAVAILABLE fallback) |
| A4 | bloom_ai refine | DONE | audit/bloom_ai.py |
| B8 | FastAPI 3 endpoints | DONE | api/main.py + api/store.py (SQLite) |
| B9 | runner.py join all | DONE | audit/runner.py |
| A5 | rewrite.py | DONE | audit/rewrite.py |
| B10 | Handover to M3 | DONE | CORS enabled + /report/{id} verified |
| ALL | Flawed paper test | DONE | tests/test_flawed_paper.py passes all 4 golden checks |

## LEARNED / NOTEBOOK (one line per session, what I understood + what blocked me)
- 2026-12-17 (B3-B10/A1-A5/ALL): Parallel subagent waves built parser, audit math, Gemini AI layer, SQLite store, runner, and FastAPI app; using `import pymupdf` removed deprecation warnings.
- 2026-12-17 (B2): Pydantic `StrictInt | StrictFloat` rejects string numbers like `"10"` and bools while accepting JSON `int`/`float`.
- 2026-12-17 (B1): Windows PowerShell setup uses `venv\Scripts\python.exe -m pytest -q`; no bash touch/printf/source.

## LOG (newest first; one line each: date | task | what changed | files)
- 2026-12-17 | B3-B10,A1-A5,ALL | implemented parser, similarity, marks, coverage, Bloom/Gemini AI, SQLite store, runner, FastAPI endpoints, and 61 passing tests | parser/*, audit/*, api/*, tests/*, requirements.txt, brain/*
- 2026-12-17 | B2 | added SubPart, Source, Question, Paper, Syllabus Pydantic models and tests | parser/models.py, tests/test_models.py, brain/07_STATE.md
- 2026-12-17 | B1 | initialized git, folders, venv (Py 3.12.10), requirements.txt, env/gitignore, smoke test | parser/, audit/, api/, web/, data/, tests/test_smoke.py, requirements.txt, .env.example, .gitignore
- 2026-12-17 | setup | brain folder created; decided to code on proposed contract | brain/*
