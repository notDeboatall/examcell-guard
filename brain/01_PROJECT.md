# PROJECT BRIEF (stable, rarely changes)

## One line
Upload a draft exam paper + syllabus (with CO mapping) + 3 years of old papers -> get a compliance report and rewrites of weak questions.

## Pipeline (3 stages, each hands JSON to the next)
INPUTS (M4) -> 1. PARSER (M1) -> 2. CHECKER (M2) -> 3. REPORT (M3 UI + M2 rewrites)

## The 4 checks
1. Repetition: overlap with the past 3 years must be < 30-40%. Method: TF-IDF + cosine similarity.
2. Mark totals: sub-question marks must add up to the question's marks. Plain Python.
3. Unit and CO balance: every unit and CO covered fairly. Percent of marks per unit / CO.
4. Bloom's level: not mostly recall. Verb list FIRST, Gemini as helper.

## Fixed stack (do not suggest alternatives)
FastAPI, PyMuPDF, python-docx, scikit-learn, pytest, SQLite (owned by M4), Gemini API (optional layer), Next.js + Recharts (M3).

## Hard design rules
- Checks 1-3 are deterministic and run OFFLINE. No network calls in them.
- Only Bloom refinement and rewrites call Gemini. App must still work if the Gemini key is missing (fallback to verb rules, rewrites return "unavailable").
- Explainability over cleverness: every flag must carry evidence (which question, which old question, what score).

## Demo target (Day 14) = the "flawed paper"
Upload it and all four must show correctly:
1. About 45% of questions flagged as copied from one past paper.
2. Unit 4 has zero questions.
3. One 5-mark adding error caught.
4. One rote question (e.g. "Define a stack") rewritten into a design-level question.
Full answer key: `08_TEST_PLAN.md`.

## Out of scope (do NOT build)
OCR / scanned PDFs, user login, multi-college tenancy, payments, local-LLM mode, guessing unit/CO when the paper does not carry them, Docker air-gap mode (later), anything not in the 4 checks.

## Known documentation tension (do not "fix" silently)
Blueprint says "air-gapped"; plan says checks are offline and only Bloom/rewrites use Gemini. Treat the PLAN as truth.
