# BRAIN INDEX: READ THIS FIRST (about 40 lines, then stop)

Project: ExamCell-Guard, an exam paper auditor for NBA/NAAC (similarity, marks, unit/CO coverage, Bloom's levels).
Me: Backend lead (parser, similarity, API) + AI second (Bloom's tagging, rewrites).
Source docs (human-owned, do NOT re-read unless a file below says so): ExamCell-Guard_Team_Plan.pdf, Blueprint PDF.

## Session start (do exactly this)
1. Read this file.
2. Read `07_STATE.md` (top block only, about 20 lines). It says what is done and what is next.
3. Pick ONE task ID from `04_MY_TASKS.md`. Read only the files in the table below for that task.
4. Do NOT scan the whole repo. Use `grep` / open specific files.

## Which file for which job
| Job | Read |
|---|---|
| Any code that touches JSON or API | `02_CONTRACT.md` |
| Where does a file go / function signature | `03_ARCHITECTURE.md` |
| Similarity / marks / unit / CO / Bloom rules and thresholds | `05_RULES.md` |
| Writing tests, fixtures, the flawed paper | `08_TEST_PLAN.md` |
| Unsure or something is unspecified | `06_DECISIONS.md` (open questions) |
| Coding style, anti-hallucination, token rules | `09_AGENT_RULES.md` |
| Scope question ("should we build X?") | `01_PROJECT.md` |
| Repo layout / setup / pasting prompts (human use) | `SETUP.md`, `MASTER_PROMPT.md` |

## Session end (do exactly this)
1. Run tests (`pytest -q`). Paste only the summary line.
2. Update `07_STATE.md`: task status, one log line, blockers, next step.
3. If you changed or assumed anything about JSON/API/rules, edit `02_CONTRACT.md` / `05_RULES.md` AND add a line to `06_DECISIONS.md`.
4. Commit small: `type(area): message`.

## Status markers used in all brain files
- FROZEN = agreed by the whole team, do not change without telling everyone.
- PROPOSED = my suggestion, not yet agreed. Code against it but keep it easy to change.
- TBD = nobody decided. Ask me. Never invent a value.
