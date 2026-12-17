# Hybrid Bloom's taxonomy classifier: deterministic verb rules first, Gemini fallback on ambiguity.
# Tags Question copies without crashing when Gemini is offline or returns unexpected values.

from typing import cast

from audit.bloom import bloom_by_verbs
from audit.config import BLOOM_ORDER
from audit.gemini_client import GeminiClient, safe_generate_json
from parser.models import BloomLevel, Question


def _build_bloom_prompt(question: Question) -> str:
    """Build a strict single-question JSON prompt for Bloom's level classification."""
    levels = " | ".join(BLOOM_ORDER)
    return (
        "Classify the following university exam question into exactly one Bloom's "
        f"taxonomy level from [{levels}].\n"
        'Return ONLY valid JSON with this schema: {"level": "<one level>"}\n\n'
        f"Question: {question.text}"
    )


def classify_bloom(
    question: Question,
    client: GeminiClient | None = None,
) -> tuple[BloomLevel, bool]:
    """Classify a question's Bloom level; returns (level, used_ai)."""
    rule_level = bloom_by_verbs(question.text)
    if rule_level is not None:
        return rule_level, False

    prompt = _build_bloom_prompt(question)
    data, error = safe_generate_json(prompt, client=client, temperature=0.0)
    if error is None and isinstance(data, dict):
        candidate = data.get("level")
        if isinstance(candidate, str) and candidate in BLOOM_ORDER:
            return cast(BloomLevel, candidate), True

    return "Understand", False


def tag_questions_bloom(
    questions: list[Question],
    client: GeminiClient | None = None,
) -> list[Question]:
    """Return copies of questions with their bloom field populated."""
    active_client = client if client is not None else GeminiClient()
    tagged: list[Question] = []
    for question in questions:
        if question.bloom is not None and question.bloom in BLOOM_ORDER:
            tagged.append(question.model_copy())
            continue
        level, _ = classify_bloom(question, client=active_client)
        tagged.append(question.model_copy(update={"bloom": level}))
    return tagged
