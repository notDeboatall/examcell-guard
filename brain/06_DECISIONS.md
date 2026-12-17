# DECISIONS + OPEN QUESTIONS (check here before assuming anything)

## Open questions (ask the team / me. Do NOT invent answers)
| # | Question | Who decides | Default for now |
|---|---|---|---|
| 1 | Do we add `sub_parts` + `source` to the question JSON? | team, reply due 1 day after message | YES, already coding with it (optional fields) |
| 2 | Paper overlap: count-based or marks-weighted? | M1+M4 | count-based; limit 35% |
| 3 | Question match threshold (0.60?) | M1, tune on flawed paper | 0.60 |
| 4 | Bloom limit that triggers BLOOM_LOW | M4 from NBA checklist | 50% (Remember + Understand) in config |
| 5 | "Fair" unit/CO share definition | M2+M4 | see `05_RULES.md` |
| 6 | Exact Gemini model id (blueprint says 2.5 Flash; may be outdated) | me | read from env `GEMINI_MODEL`, verify in official docs before use |
| 7 | Where does M4's SQLite store reports (schema)? | M4 | in-memory/JSON files until schema arrives |
| 8 | Past-paper `year` and `course`: from filename, upload form, or inside the PDF? | team | upload form field (PROPOSED) |

## Decisions made (newest first)
(format: YYYY-MM-DD | decision | why | told whom)
- 2026-12-17 | Set audit/config.py placeholders: PAPER_OVERLAP_LIMIT_PCT=35.0, BLOOM_LOW_THRESHOLD_PCT=50.0 (Remember+Understand), UNIT_FAIR=10..40%; store synthetic fixtures in tests/fixtures/ | user approved defaults so full backend can run end-to-end without editing M4 data/ | user (backend lead)
- 2026-12-17 | Start backend now on the PROPOSED contract; do not wait for the team | the mark-sum demo needs sub_parts; models live in one file (parser/models.py) so a change is cheap; Week 1 is learning time | message with sub_parts + source sent to team, freeze after reply or deadline
