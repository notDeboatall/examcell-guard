# STATE (update at the end of EVERY session; agent reads only the top block)

## CURRENT (keep this block under 20 lines, overwrite each time)
- Date: 2026-12-17
- Phase: 1 (learn + mini task)
- Last done: B2 (Pydantic models in parser/models.py + tests/test_models.py)
- In progress: none
- Next step: B3 extract_text for PDF/DOCX in parser/extract.py (and freeze B0 contract after team deadline)
- Blockers: none
- Tests: `venv\Scripts\python.exe -m pytest -q` -> `10 passed in 0.13s`
- Contract status: PROPOSED, team message sent/ to be sent 2026-12-17; freeze after replies or deadline. sub_parts/source are optional fields.

## TASK BOARD (status: TODO / DOING / DONE / BLOCKED)
| ID | Task | Status | Notes |
|---|---|---|---|
| B0 | Send contract msg, then freeze | DOING | do not block B1/B2 on it |
| B1 | Repo + venv + pytest | DONE | Windows/PowerShell, Python 3.12.10; run tests with venv\Scripts\python.exe -m pytest -q |
| B2 | Pydantic models | DONE | parser/models.py + tests/test_models.py on feat/b2-models |
| B3 | extract_text PDF/DOCX | TODO | |
| B4 | split_questions | TODO | |
| B5 | TF-IDF find_repeats | TODO | |
| A1 | Bloom verb rules | TODO | |
| A2 | Gemini basics script | TODO | |
| B6 | Parser -> clean JSON | TODO | |
| B7 | overlap_pct + REPEAT flags | TODO | |
| A3 | gemini_client wrapper | TODO | |
| A4 | bloom_ai refine | TODO | |
| B8 | FastAPI 3 endpoints | TODO | |
| B9 | runner.py join all | TODO | |
| A5 | rewrite.py | TODO | |
| B10 | Handover to M3 | TODO | |
| ALL | Flawed paper test | TODO | |

## LEARNED / NOTEBOOK (one line per session, what I understood + what blocked me)
- 2026-12-17 (B2): Pydantic `StrictInt | StrictFloat` rejects string numbers like `"10"` and bools while accepting JSON `int`/`float`.
- 2026-12-17 (B1): Windows PowerShell setup uses `venv\Scripts\python.exe -m pytest -q`; no bash touch/printf/source.

## LOG (newest first; one line each: date | task | what changed | files)
- 2026-12-17 | B2 | added SubPart, Source, Question, Paper, Syllabus Pydantic models and tests | parser/models.py, tests/test_models.py, brain/07_STATE.md
- 2026-12-17 | B1 | initialized git, folders, venv (Py 3.12.10), requirements.txt, env/gitignore, smoke test | parser/, audit/, api/, web/, data/, tests/test_smoke.py, requirements.txt, .env.example, .gitignore
- 2026-12-17 | setup | brain folder created; decided to code on proposed contract | brain/*
