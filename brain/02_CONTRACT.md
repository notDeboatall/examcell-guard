# DATA + API CONTRACT (single source of truth)

STATUS: Question fields q_no/text/marks/unit/co/bloom = FROZEN (from team plan). `sub_parts`, `source`, report shape = PROPOSED. Message sent to team on 2026-12-17; they have until the next day to object, then I mark them FROZEN. Coding starts NOW against the proposed version.

CHANGE-COST RULE: the whole contract lives in ONE file, `parser/models.py`. `sub_parts` and `source` are OPTIONAL with defaults (`[]` and `null`), so the frozen fields never break. Any change = edit models.py + its tests, nothing else. Announce any change to the whole team BEFORE making it.

## Question object
```json
{
  "q_no": "3",
  "text": "Explain stack and queue with examples.",
  "marks": 10,
  "unit": 2,
  "co": ["CO2"],
  "bloom": null,
  "sub_parts": [
    {"label": "a", "text": "...", "marks": 5},
    {"label": "b", "text": "...", "marks": 5}
  ],
  "source": {"file": "draft.pdf", "page": 2}
}
```
- FROZEN: q_no (string), text (string), marks (number), unit (int or null), co (list of strings or empty), bloom (null | one of the 6 level names).
- PROPOSED: `sub_parts` (needed for the mark-sum check; empty list if none), `source` (for the split-view UI).
- Unit/CO come from tags printed in the paper by default. If absent -> null / [] and the paper gets a `PARSE_WARNING`. Never guess.
- `bloom` is null out of the parser. The AI layer fills it.
- Bloom level names (exact strings): Remember, Understand, Apply, Analyze, Evaluate, Create.

## Paper object (parser output)
```json
{"paper_id": "p_001", "role": "draft|past", "year": 2024, "course": "Data Structures",
 "questions": [ ...Question ], "warnings": [ "..." ]}
```

## Syllabus object (PROPOSED)
```json
{"course": "Data Structures",
 "units": [{"unit": 1, "title": "...", "weightage_pct": null}],
 "cos": [{"co": "CO1", "text": "...", "units": [1]}]}
```
`weightage_pct` is null when the syllabus does not give it. See TBD in `05_RULES.md`.

## API (3 endpoints, FROZEN names; bodies PROPOSED)
### POST /upload  (multipart)
fields: `draft` (1 file), `syllabus` (1 file), `past_papers` (0..n files)
returns: `{"paper_id": "p_001", "warnings": []}`

### POST /audit/{paper_id}
runs: parse (if not done) -> similarity -> marks -> unit/CO -> Bloom tagging
returns: `{"paper_id": "...", "status": "done|failed", "error": null}`

### GET /report/{paper_id}
```json
{
  "paper_id": "p_001",
  "scorecard": {
    "overlap_pct": 45.0,
    "mark_errors": 1,
    "unit_coverage_pct": {"1": 22, "2": 30, "3": 28, "4": 0, "5": 20},
    "co_coverage_pct": {"CO1": 20, "CO2": 25},
    "bloom_distribution_pct": {"Remember": 40, "Understand": 20, "Apply": 20, "Analyze": 10, "Evaluate": 5, "Create": 5}
  },
  "flags": [
    {"type": "REPEAT", "q_no": "2", "severity": "high",
     "message": "Matches 2024 Q3 (score 0.91)",
     "evidence": {"matched_year": 2024, "matched_q_no": "3", "score": 0.91}}
  ],
  "rewrites": [
    {"q_no": "5", "original": "Define a stack.", "suggested": "...", "target_bloom": "Create"}
  ]
}
```
Flag `type` enum: REPEAT, MARK_SUM, UNIT_GAP, CO_GAP, BLOOM_LOW, PARSE_WARNING. Severity: low | medium | high.

## Errors (PROPOSED)
`{"error": {"code": "BAD_FILE|NOT_FOUND|PARSE_FAILED|AI_UNAVAILABLE", "message": "..."}}` with proper HTTP status.

## Change log of this file
(add: date, what changed, who was told)
- 2026-12-17 | proposed sub_parts + source sent to team; coding started on the proposal | told: group chat
