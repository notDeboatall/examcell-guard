# Unit tests for GeminiClient configuration checks, JSON parsing, retries, and fallbacks.
# Uses fake client factories so tests run fully offline without hitting the Gemini API.

from types import SimpleNamespace

import pytest

from audit.gemini_client import AIUnavailableError, GeminiClient, safe_generate_json


class _FakeModels:
    def __init__(self, responses: list[object]) -> None:
        self._responses = responses
        self.calls = 0

    def generate_content(self, **_kwargs: object) -> object:
        idx = self.calls
        self.calls += 1
        item = self._responses[idx]
        if isinstance(item, Exception):
            raise item
        return SimpleNamespace(text=item)


def test_missing_key_or_model_marks_unavailable() -> None:
    no_key = GeminiClient(api_key="", model="gemini-2.5-flash")
    no_model = GeminiClient(api_key="test-key", model="")
    assert no_key.is_available() is False
    assert no_model.is_available() is False

    with pytest.raises(AIUnavailableError):
        no_key.generate_json("hello")

    data, err = safe_generate_json("hello", client=no_model)
    assert data is None
    assert err == "AI_UNAVAILABLE"


def test_generate_json_success_and_code_fence_stripping() -> None:
    models = _FakeModels(['```json\n{"level": "Apply"}\n```'])
    fake_client = SimpleNamespace(models=models)
    client = GeminiClient(
        api_key="test-key",
        model="gemini-2.5-flash",
        client_factory=lambda _k, _t: fake_client,
    )
    assert client.is_available() is True
    assert client.generate_json("prompt") == {"level": "Apply"}
    assert models.calls == 1


def test_generate_json_retries_then_succeeds() -> None:
    models = _FakeModels(["not-json", RuntimeError("transient"), '{"ok": true}'])
    fake_client = SimpleNamespace(models=models)
    client = GeminiClient(
        api_key="test-key",
        model="gemini-2.5-flash",
        max_retries=2,
        client_factory=lambda: fake_client,
    )
    assert client.generate_json("prompt") == {"ok": True}
    assert models.calls == 3


def test_generate_json_exhausts_retries_and_safe_helper_falls_back() -> None:
    models = _FakeModels([RuntimeError("fail 1"), "bad-json", ValueError("fail 3")])
    fake_client = SimpleNamespace(models=models)
    client = GeminiClient(
        api_key="test-key",
        model="gemini-2.5-flash",
        max_retries=2,
        client_factory=lambda _key: fake_client,
    )
    with pytest.raises(AIUnavailableError):
        client.generate_json("prompt")
    assert models.calls == 3

    models_fail = _FakeModels([RuntimeError("down")])
    client_fail = GeminiClient(
        api_key="test-key",
        model="gemini-2.5-flash",
        max_retries=0,
        client_factory=lambda: SimpleNamespace(models=models_fail),
    )
    data, err = safe_generate_json("prompt", client=client_fail)
    assert data is None
    assert err == "AI_UNAVAILABLE"
