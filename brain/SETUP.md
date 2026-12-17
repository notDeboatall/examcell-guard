# SETUP: where each file goes + first-session steps

## Folder layout (repo root = `examcell-guard/`)
```
examcell-guard/
├── AGENTS.md               <- from zip root (tells Antigravity to read brain/00_INDEX.md)
├── .gitignore              <- add: .env  venv/  __pycache__/  *.pyc  .pytest_cache/
├── .env                    <- GEMINI_API_KEY=...   GEMINI_MODEL=...   (NEVER commit)
├── .env.example            <- same keys, empty values (commit this)
├── requirements.txt
├── brain/                  <- all .md files from the zip
│   ├── 00_INDEX.md ... 09_AGENT_RULES.md
│   ├── MASTER_PROMPT.md    <- for me, not for the agent
│   └── SETUP.md            <- this file
├── parser/   __init__.py   <- models.py, extract.py, split.py, syllabus.py (later)
├── audit/    __init__.py   <- similarity.py, bloom.py, gemini_client.py, config.py (later)
├── api/      __init__.py   <- main.py (later)
├── web/                    <- M3's Next.js app
├── data/                   <- M4's papers + answer_key.json (read-only for me)
└── tests/
```
Rules: team-shared truth = 01, 02, 03, 05, 06, 08. Personal = 04, 07, MASTER_PROMPT. Commit `brain/` so teammates can see the contract, but only I edit 04 and 07.

## First session, step by step
```bash
mkdir examcell-guard && cd examcell-guard
git init
# copy AGENTS.md and brain/ from the zip into this folder
mkdir parser audit api web data tests
touch parser/__init__.py audit/__init__.py api/__init__.py
python3 -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install fastapi uvicorn pydantic pymupdf python-docx scikit-learn pytest httpx python-dotenv python-multipart
pip freeze > requirements.txt
printf "GEMINI_API_KEY=\nGEMINI_MODEL=\n" > .env.example
cp .env.example .env
printf ".env\nvenv/\n__pycache__/\n*.pyc\n.pytest_cache/\n" > .gitignore
git add . && git commit -m "chore: repo skeleton + brain folder"
```
(`python-multipart` is needed by FastAPI for file uploads. The Gemini SDK is installed later, in task A2.)

Then: open the folder in Antigravity, paste `MASTER_PROMPT.md` with `{TASK_ID}` = B1, then B2.

## Message to send the team (B0)
> I'm starting the parser with this question JSON: q_no, text, marks, unit, co, bloom, plus two new fields: sub_parts (list of {label, text, marks}) and source (file, page). I need sub_parts for the mark-sum check. The report format is in brain/02_CONTRACT.md. Please reply by tomorrow if you want any change. After that I'll mark it frozen. Also M4: when you build the flawed paper, please print the unit and CO tag next to each question, and put the year and course in the filename (e.g. DS_2024.pdf).
