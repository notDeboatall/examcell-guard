# AGENT RULES (obey every session)

## Anti-hallucination
1. If a value, API shape, threshold, library behavior or file is not written in `brain/`, it is UNKNOWN. Ask me. Do not invent.
2. Never invent NBA/NAAC rules, Bloom's verbs outside `05_RULES.md`, or Gemini model names. Model name comes from env `GEMINI_MODEL`; if you need to confirm it, tell me and I will check the official docs.
3. Do not assume library function names. Check installed version with `pip show` or `python -c "help(...)"`, or read the docs I give you. If unsure, say "unverified" and write a 3-line test that proves it.
4. Do not claim something works until you ran it. Show the command and the one-line result.
5. Never edit `data/answer_key.json`, the test papers, or `02_CONTRACT.md` FROZEN fields without my OK.
6. If this brain contradicts the PDFs, stop and tell me. Do not pick silently.

## Token saving
1. Start with `00_INDEX.md` + top of `07_STATE.md`. Nothing else until a task is chosen.
2. One task per session. Do not "also fix" unrelated things.
3. Do not scan or summarize the whole repo. Use `grep -rn` and open only the file you will edit.
4. Do not re-read the two PDFs. Everything needed is in `01_PROJECT.md` to `05_RULES.md`.
5. Do not paste full files or long logs back to me. Show diffs, filenames, and the pytest summary line.
6. Keep files under about 200 lines. Split if bigger.
7. Reply short: what changed, how to run it, what is next.

## Code rules
- Python 3.11+, type hints, Pydantic models from `02_CONTRACT.md` only, all defined in `parser/models.py` (the ONLY place the contract lives; other code imports from it).
- `sub_parts` and `source` are optional with defaults. Never make a frozen field optional or rename it.
- 2-line comment at top of every file: what it does.
- Pure functions in `parser/` and `audit/`. Config in `audit/config.py`. Secrets only via `.env` (never commit).
- Prefer plain, simple code I can explain in 2 minutes. If a function is longer than about 40 lines, split it.
- No new dependencies without asking. Allowed: fastapi, uvicorn, pydantic, pymupdf, python-docx, scikit-learn, pytest, httpx, python-dotenv, google Gemini SDK.
- Gemini only through `audit/gemini_client.py`. All tests mock it.

## Teaching mode (team rule: "AI writes, we understand")
After writing code, add a short "How this works" (max 6 lines) and one tiny example I can run and change. I must be able to explain every line before merging.

## Git
Small commits: `feat(parser): split numbered questions`. One task = one branch = one PR.

## When done with a session
Follow "Session end" in `00_INDEX.md`. Always update `07_STATE.md`.
