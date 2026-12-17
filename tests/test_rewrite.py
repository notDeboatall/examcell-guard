# Unit tests for hybrid Bloom classification (bloom_ai.py) and question rewrites (rewrite.py).
# Verifies verb-first skipping of Gemini, invalid response fallbacks, and offline safety.

from types import SimpleNamespace

from audit.bloom_ai import classify_bloom, tag_questions_bloom
from audit.gemini_client import GeminiClient
from audit.rewrite import rewrite_flagged_questions, rewrite_question
from parser.models import Question


def _fake_gemini(raw_text: str) -> tuple[GeminiClient, list[str]]:
    prompts: list[str] = []

    def generate_content(**kwargs: object) -> object:
        prompts.append(str(kwargs.get("contents", "")))
        return SimpleNamespace(text=raw_text)

    fake_client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    client = GeminiClient(
        api_key="test-key",
        model="gemini-2.5-flash",
        max_retries=0,
        client_factory=lambda: fake_client,
    )
    return client, prompts


def _question(q_no: str, text: str, bloom: str | None = None) -> Question:
    return Question(q_no=q_no, text=text, marks=10, unit=2, co=["CO2"], bloom=bloom)


def test_classify_bloom_verb_hit_skips_gemini() -> None:
    client, prompts = _fake_gemini('{"level": "Create"}')
    level, used_ai = classify_bloom(_question("1", "Define normalization."), client=client)
    assert level == "Remember"
    assert used_ai is False
    assert prompts == []


def test_classify_bloom_ambiguous_uses_gemini_and_rejects_invalid() -> None:
    ambiguous = _question("2", "Consider two sorting algorithms on sparse inputs.")
    client_ok, prompts = _fake_gemini('{"level": "Analyze"}')
    level, used_ai = classify_bloom(ambiguous, client=client_ok)
    assert level == "Analyze"
    assert used_ai is True
    assert len(prompts) == 1

    client_bad, _ = _fake_gemini('{"level": "Invent"}')
    bad_level, bad_used_ai = classify_bloom(ambiguous, client=client_bad)
    assert bad_level == "Understand"
    assert bad_used_ai is False


def test_tag_questions_bloom_returns_updated_copies() -> None:
    client, prompts = _fake_gemini('{"level": "Evaluate"}')
    q1 = _question("1", "Define a B-tree.")
    q2 = _question("2", "How do two hashing schemes behave under heavy load?")
    tagged = tag_questions_bloom([q1, q2], client=client)
    assert q1.bloom is None
    assert tagged[0].bloom == "Remember"
    assert tagged[1].bloom == "Evaluate"
    assert len(prompts) == 1


def test_rewrite_question_success_and_offline_fallback() -> None:
    q = _question("1", "Define deadlock in operating systems.", bloom="Remember")
    client_ok, _ = _fake_gemini(
        '{"suggested": "Design a resource allocation protocol to prevent deadlock."}'
    )
    ok_rewrite = rewrite_question(q, target_level="Create", client=client_ok)
    assert ok_rewrite.q_no == "1"
    assert ok_rewrite.target_bloom == "Create"
    assert ok_rewrite.note is None
    assert "Design" in ok_rewrite.suggested

    offline_client = GeminiClient(api_key="", model="")
    fallback = rewrite_question(q, target_level="Create", client=offline_client)
    assert fallback.suggested == q.text
    assert fallback.note == "AI_UNAVAILABLE"

    empty_client, _ = _fake_gemini('{"suggested": "   "}')
    empty_fallback = rewrite_question(q, target_level="Create", client=empty_client)
    assert empty_fallback.suggested == q.text
    assert empty_fallback.note == "AI_UNAVAILABLE"


def test_rewrite_flagged_questions_targets_repeats_and_remember() -> None:
    q1 = _question("1", "Define paging.", bloom="Remember")
    q2 = _question("2", "Analyze cache misses.", bloom="Analyze")
    q3 = _question("3", "Explain virtual memory.", bloom="Understand")
    client, _ = _fake_gemini('{"suggested": "Design a multi-level page table scheme."}')

    rewrites = rewrite_flagged_questions([q1, q2, q3], repeat_q_nos={"2"}, client=client)
    assert [r.q_no for r in rewrites] == ["1", "2"]
