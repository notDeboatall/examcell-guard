# Higher-Bloom question rewrite generator using Gemini with safe offline fallback.
# Rewrites REPEAT-flagged or Remember-level questions while preserving unit, CO, and marks.

from audit.gemini_client import GeminiClient, safe_generate_json
from parser.models import BloomLevel, Question, Rewrite


def _build_rewrite_prompt(question: Question, target_level: BloomLevel) -> str:
    """Build a constrained JSON prompt for rewriting a question to a target Bloom level."""
    co_text = ", ".join(question.co) if question.co else "unspecified"
    unit_text = str(question.unit) if question.unit is not None else "unspecified"
    return (
        f"Rewrite the exam question below to target Bloom's taxonomy level '{target_level}'.\n"
        "Constraints:\n"
        f"- Keep the exact same topic, syllabus unit ({unit_text}), CO ({co_text}), "
        f"and marks ({question.marks}).\n"
        "- Do NOT fabricate new syllabus facts or unrelated concepts.\n"
        "- Output exactly one rewritten question string with no extra commentary.\n"
        'Return ONLY valid JSON: {"suggested": "<one rewritten question>"}\n\n'
        f"Original question: {question.text}"
    )


def rewrite_question(
    question: Question,
    target_level: BloomLevel = "Create",
    client: GeminiClient | None = None,
) -> Rewrite:
    """Generate a higher-Bloom Rewrite for a question, falling back cleanly if AI fails."""
    prompt = _build_rewrite_prompt(question, target_level)
    data, error = safe_generate_json(prompt, client=client, temperature=0.2)
    if error is None and isinstance(data, dict):
        suggested = data.get("suggested")
        if isinstance(suggested, str) and suggested.strip():
            return Rewrite(
                q_no=question.q_no,
                original=question.text,
                suggested=suggested.strip(),
                target_bloom=target_level,
                note=None,
            )

    return Rewrite(
        q_no=question.q_no,
        original=question.text,
        suggested=question.text,
        target_bloom=target_level,
        note="AI_UNAVAILABLE",
    )


def rewrite_flagged_questions(
    questions: list[Question],
    repeat_q_nos: set[str],
    client: GeminiClient | None = None,
    target_level: BloomLevel = "Create",
) -> list[Rewrite]:
    """Rewrite questions that are repeated or at Remember level."""
    active_client = client if client is not None else GeminiClient()
    rewrites: list[Rewrite] = []
    for question in questions:
        if question.q_no in repeat_q_nos or question.bloom == "Remember":
            rewrites.append(
                rewrite_question(
                    question,
                    target_level=target_level,
                    client=active_client,
                )
            )
    return rewrites
