# MY TASKS (Backend lead = M1 scope, AI second = Bloom + rewrite from M2 scope)

Assumption: I own all of M1 (parser, similarity, API skeleton) plus the AI parts of M2 (Bloom's tagging, Gemini rewrite). Mark-sum and unit/CO math are M2's teammate's; I integrate them. If this is wrong, edit this file first.

Each task: ID, what, Definition of Done (DoD). Do ONE task per session. Mark status in `07_STATE.md`.

## Phase 0: Day 1 (with team, about 3h)
- B0 Send the contract message to the team (text in `SETUP.md`), then freeze `02_CONTRACT.md` after replies or the 1-day deadline. Coding of B1/B2 does NOT wait for this. DoD: message sent, then contract marked FROZEN with date logged.
- B1 Repo + folders + venv + `requirements.txt` + `pytest` runs (even with 1 dummy test). DoD: `pytest -q` passes.

## Phase 1: Days 2-7 learn + mini task (each step small, explained before merge)
- B2 Models: Pydantic classes matching the contract. DoD: a sample JSON validates; a bad one is rejected.
- B3 `extract_text` for PDF and DOCX. DoD: prints text of 1 PDF + 1 DOCX from `data/`.
- B4 `split_questions`: numbering (Q1, 1(a)), marks ([5], (5 marks)), unit/CO tags if printed. DoD: >= 90% of questions in 3 sample papers split correctly (compare to hand-made JSON).
- B5 TF-IDF + cosine: `find_repeats`. DoD (Day 7 mini task): 20 new questions vs 100 old ones, prints matches above 0.60.
- A1 Bloom verb table + `bloom_by_verbs`. DoD: unit tests for each of the 6 levels; "Define a stack" -> Remember.
- A2 Learn Gemini API basics: one script that sends a question and gets JSON back. DoD: runs with key from `.env`.

## Phase 2: Days 8-14 build
- B6 Parser outputs clean JSON for draft + past + syllabus (Days 8-9). DoD: files in `data/parsed/` validate against models.
- B7 `overlap_pct` + REPEAT flags with evidence (Days 8-9). DoD: flawed paper -> about 45%.
- A3 `gemini_client.py` wrapper: env key, timeout, retries, JSON-only, graceful failure. DoD: with key removed, returns a clear `AI_UNAVAILABLE`, app does not crash.
- A4 `bloom_ai.py`: use Gemini only where verbs are ambiguous. DoD: output always one of 6 valid names, else fallback to verb result.
- B8 FastAPI: /upload, /audit/{id}, /report/{id} (Days 9-11). DoD: Postman/curl run through all 3 on the flawed paper.
- B9 `runner.py` joins parser + similarity + M2's marks/coverage + Bloom (Days 10-11). DoD: one function returns a Report matching the contract.
- A5 `rewrite.py` for flagged / BLOOM_LOW questions (Days 11-13). DoD: "Define a stack" -> design-level question; each rewrite keeps the same unit/CO topic.
- B10 Real-API handover to M3: share example `/report` JSON + CORS enabled (Day 10-11). DoD: M3's site reads the real API.
- ALL Test on flawed paper vs answer key (Days 12-14). DoD: all 4 demo results correct.

## Daily habit (from team plan)
2-line comment at top of each file, small pytest per function, small commits, explain-before-merge, one-line notebook entry.

## Understand-before-merge checklist (every task)
Can I explain it? Did I run a tiny example? Did I change one thing and see the result change?
