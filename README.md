```text
EXAMCELL-GUARD
NBA / NAAC EXAM PAPER COMPLIANCE AUDITOR
```

> Deterministic exam-paper auditing with optional AI refinement.  
> Built for speed, auditability, and zero black-box scoring.

---

## `01` — OVERVIEW

**ExamCell-Guard** audits a draft question paper against a course syllabus and up to 3 years of past papers, returning an evidence-backed compliance report and higher-order Bloom rewrites.

```text
[ DRAFT PDF/DOCX ] ──┐
[ SYLLABUS JSON  ] ──┼──▶ 01 PARSER ──▶ 02 AUDIT ENGINE ──▶ 03 REPORT JSON
[ PAST PAPERS    ] ──┘       (M1)         (M1 + M2 + AI)       (/report/{id})
```

| Check | Method | Execution | Output |
| :--- | :--- | :--- | :--- |
| **01 / Repetition** | TF-IDF + cosine similarity (`>= 0.60`, 3-yr window) | Offline | `overlap_pct`, `REPEAT` flags |
| **02 / Mark Totals** | Sub-part sum verification (`sum == parent`) | Offline | `mark_errors`, `MARK_SUM` flags |
| **03 / Unit & CO Balance** | Marks share per Unit & Course Outcome | Offline | `UNIT_GAP`, `CO_GAP` flags |
| **04 / Bloom & Rewrites** | Verb-first classifier + Gemini fallback/rewrite | Hybrid | `bloom_distribution_pct`, `BLOOM_LOW`, `rewrites` |

---

## `02` — ARCHITECTURE

```text
examcell-guard/
├── parser/        # extract.py, split.py, syllabus.py, models.py (Pydantic contract)
├── audit/         # similarity.py, marks.py, coverage.py, bloom.py, bloom_ai.py, rewrite.py, runner.py, config.py
├── api/           # main.py (FastAPI + CORS), store.py (SQLite persistence)
├── tests/         # unit + API + golden flawed-paper end-to-end suite
├── web/           # M3 Next.js + Recharts frontend
└── data/          # M4 real exam papers & answer_key.json
```

**Design invariants:**
- **Single contract:** All Pydantic schemas live in `parser/models.py`.
- **Offline core:** Similarity, mark-sum, and unit/CO coverage require zero network calls.
- **Isolated AI:** `google.genai` is imported exclusively in `audit/gemini_client.py`; missing keys degrade gracefully to `AI_UNAVAILABLE`.

---

## `03` — QUICKSTART (WINDOWS / POWERSHELL)

```powershell
# 1. Create and populate environment
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Configure environment (optional for offline checks; required for live Gemini)
Copy-Item .env.example .env
# Set GEMINI_API_KEY and GEMINI_MODEL inside .env

# 3. Verify suite (all AI calls mocked offline)
venv\Scripts\python.exe -m pytest -q

# 4. Launch API server
venv\Scripts\python.exe -m uvicorn api.main:app --reload
```

Interactive API docs: **`http://127.0.0.1:8000/docs`**

---

## `04` — API CONTRACT

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/upload` | Multipart upload (`draft`, `syllabus`, `past_papers[]`) $\rightarrow$ `paper_id` |
| `POST` | `/audit/{paper_id}` | Runs parser, deterministic checks, Bloom tagging, and rewrites |
| `GET` | `/report/{paper_id}` | Returns `scorecard`, `flags` (with evidence), and `rewrites` |

**Flag types:** `REPEAT` · `MARK_SUM` · `UNIT_GAP` · `CO_GAP` · `BLOOM_LOW` · `PARSE_WARNING`  
**Error codes:** `BAD_FILE` (`400`) · `NOT_FOUND` (`404`) · `PARSE_FAILED` (`422`) · `AI_UNAVAILABLE` (`503` / fallback note)

---

## `05` — THRESHOLDS (`audit/config.py`)

| Parameter | Default | Scope |
| :--- | :--- | :--- |
| `QUESTION_MATCH_THRESHOLD` | `0.60` | Minimum cosine similarity for `REPEAT` |
| `PAPER_OVERLAP_LIMIT_PCT` | `35.0%` | Draft paper overlap ceiling |
| `UNIT_FAIR_MIN_PCT` / `MAX_PCT` | `10.0%` / `40.0%` | Fair unit coverage band (when syllabus omits `weightage_pct`) |
| `BLOOM_LOW_THRESHOLD_PCT` | `50.0%` | Max combined `Remember` + `Understand` marks share |
| `PAST_YEARS_WINDOW` | `3` | Lookback window for historical papers |

---

## `06` — STACK

`Python 3.12` · `FastAPI` · `Pydantic v2` · `PyMuPDF` · `python-docx` · `scikit-learn` · `SQLite` · `google-genai` · `pytest`
