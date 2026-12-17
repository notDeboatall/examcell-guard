# ARCHITECTURE (where things live)

## Repo layout (one folder per area, agreed on Day 1)
```
parser/    M1  PDF/DOCX -> Question JSON
audit/     M2  checks + similarity + Bloom + rewrite
api/       M1+M2 FastAPI app
web/       M3  Next.js (not mine)
data/      M4  test papers, answer key, SQLite schema
brain/     these notes
tests/     pytest, mirrors folders above
```

## My modules (PROPOSED file names; one job per file, files under about 200 lines)
| File | Job | Owner |
|---|---|---|
| parser/extract.py | `extract_text(path) -> list[PageText]` (PDF via PyMuPDF, DOCX via python-docx) | me (M1) |
| parser/split.py | `split_questions(pages) -> list[Question]` regex for Q1, 1(a), marks like [5] | me (M1) |
| parser/syllabus.py | `parse_syllabus(path) -> Syllabus` | me (M1) |
| parser/models.py | Pydantic models = exactly `02_CONTRACT.md` | me (M1) |
| audit/similarity.py | `find_repeats(draft, past, threshold) -> list[Match]`, `overlap_pct(...)` | me (M1) |
| api/main.py | 3 endpoints, thin: call modules, no logic here | me (M1) + M2 |
| api/store.py | read/write via SQLite | M4 schema, I call it |
| audit/marks.py, audit/coverage.py | mark-sum, unit/CO % | M2 (teammate); I only call them |
| audit/bloom.py | `bloom_by_verbs(q) -> level|None` | me (AI role) |
| audit/gemini_client.py | one wrapper: key from env, timeout, retry, JSON-only output | me (AI role) |
| audit/bloom_ai.py | refine ambiguous Bloom tags with Gemini | me (AI role) |
| audit/rewrite.py | `rewrite_question(q, target_level) -> str` | me (AI role) |
| audit/runner.py | `run_audit(paper_id) -> Report` ties all checks together | shared, I start it |

## Rules of the structure
- Pure functions in `parser/` and `audit/` (data in, data out). No file/DB/network inside check functions.
- `api/` only: validate input, call runner, store, return JSON.
- Gemini is imported ONLY in `audit/gemini_client.py`. Everything else calls that wrapper.
- Config (thresholds, model name, API key) lives in `audit/config.py` + `.env`. Never hardcode.

## Flow for POST /audit
load papers -> (parse if needed) -> similarity(draft vs past) -> marks -> coverage -> bloom (verbs -> Gemini only if ambiguous) -> rewrites for flagged questions -> assemble Report -> store.
