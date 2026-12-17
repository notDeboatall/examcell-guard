# CHECK RULES + THRESHOLDS (all values live in audit/config.py)

Source: team plan table. Numbers marked TBD/PROPOSED are placeholders. Do not treat them as official NBA/NAAC rules.

## 1. Repetition
- Method: TF-IDF (fit on past + draft questions) + cosine similarity. Local only.
- Two different numbers exist. Do not mix them:
  - QUESTION_MATCH_THRESHOLD = 0.60 (PROPOSED; plan's Day 7 task uses 60%). A draft question is "repeated" if its best match in the past 3 years is >= this.
  - PAPER_OVERLAP_LIMIT = 30..40% (from plan). Paper overlap % = repeated questions / total questions. TBD whether marks-weighted. Default: count-based, store both in report.
- Past papers: only the last 3 years. Evidence = matched year + q_no + score.
- Preprocess: lowercase, strip q numbers and "[5]" markers, keep it simple. Do not add stemming/embeddings unless a test fails.
- Known limit: paraphrased repeats can slip through TF-IDF. State this honestly, do not hide it.

## 2. Mark totals (M2's teammate owns, I call it)
- If sub_parts exist: sum(sub_part.marks) == question.marks. Else skip.
- Optional paper-level: sum of question marks == paper total if printed. TBD.

## 3. Unit and CO balance (M2's teammate owns)
- % of marks per unit and per CO.
- UNIT_GAP: any unit with 0 marks (this is the Unit 4 demo). CO_GAP: same for CO.
- "Fairly" is TBD: PROPOSED = compare to syllabus `weightage_pct` if given, else flag a unit below 10% or above 40% (placeholder).

## 4. Bloom's level (mine)
Order: (a) verb rules -> (b) Gemini only if ambiguous -> (c) fallback to verb result.
Verb table (PROPOSED, based on revised Bloom's; keep lists in config, lowercase):
| Level | Verbs |
|---|---|
| Remember | define, list, state, name, recall, identify, what is, write the syntax |
| Understand | explain, describe, summarize, classify, discuss, illustrate, differentiate |
| Apply | solve, apply, implement, compute, demonstrate, trace, write a program, show |
| Analyze | analyze, compare, derive, examine, distinguish, find the complexity |
| Evaluate | evaluate, justify, critique, assess, recommend |
| Create | design, develop, construct, propose, formulate |
- Match on the FIRST command verb in the question. If several levels match, take the first verb in the text. If none -> "ambiguous" -> Gemini.
- BLOOM_LOW flag: share of marks in Remember (PROPOSED: Remember + Understand) above a limit. Limit = TBD (blueprint mentions "80% rote recall" as the problem to prevent). Put in config.
- Gemini prompt rules: give one question, ask for JSON `{"level": "<one of 6>"}`, temperature low, reject any other value.

## 5. Rewrite (mine)
- Triggers: REPEAT-flagged or BLOOM_LOW (Remember-level) questions.
- Input: the question, its unit/CO, target level (default one or two levels up, "Create" for the demo).
- Must keep: same topic, same unit, similar marks. Output = 1 question string, no extra commentary.
- Must NOT fabricate facts (no invented syllabus content). If unsure, return the original with `note`.
- Gemini down -> `AI_UNAVAILABLE`, never crash.
