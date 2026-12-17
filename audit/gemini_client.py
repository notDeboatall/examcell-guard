# Resilient Gemini API wrapper for JSON generation with retries and offline fallback.
# This is the sole module permitted to import google.genai across the codebase.

import inspect
import json
import re
from typing import Any, Callable

from google import genai
from google.genai import types

from audit.config import (
    GEMINI_API_KEY,
    GEMINI_MAX_RETRIES,
    GEMINI_MODEL,
    GEMINI_TIMEOUT_S,
)


class AIUnavailableError(Exception):
    """Raised when Gemini credentials are missing or all generation attempts fail."""


def _parse_json_response(raw_text: str | None) -> dict[str, Any]:
    """Strip optional markdown code fences and parse a JSON object from model output."""
    if not raw_text or not raw_text.strip():
        raise ValueError("Empty Gemini response text")

    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*\n?", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\n?```\s*$", "", cleaned).strip()

    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object from Gemini")
    return parsed


def _invoke_factory(factory: Callable[..., Any], api_key: str, timeout_s: float) -> Any:
    """Invoke a custom client_factory supporting 0, 1 (api_key), or 2 args."""
    try:
        params = list(inspect.signature(factory).parameters.values())
    except (TypeError, ValueError):
        return factory(api_key, timeout_s)

    positional = [
        p
        for p in params
        if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    ]
    has_varargs = any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in params)
    if has_varargs or len(positional) >= 2:
        return factory(api_key, timeout_s)
    if len(positional) == 1:
        return factory(api_key)
    return factory()


class GeminiClient:
    """Thin JSON-oriented Gemini client with retries and AIUnavailableError mapping."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_s: float = GEMINI_TIMEOUT_S,
        max_retries: int = GEMINI_MAX_RETRIES,
        client_factory: Callable[..., Any] | None = None,
    ) -> None:
        raw_key = GEMINI_API_KEY if api_key is None else api_key
        raw_model = GEMINI_MODEL if model is None else model
        self.api_key = raw_key.strip()
        self.model = raw_model.strip()
        self.timeout_s = float(timeout_s)
        self.max_retries = max(0, int(max_retries))
        self._client_factory = client_factory

    def is_available(self) -> bool:
        """Return True only when both api_key and model are non-empty."""
        return bool(self.api_key and self.model)

    def _build_client(self) -> Any:
        """Instantiate either the injected test client or the official google-genai Client."""
        if self._client_factory is not None:
            return _invoke_factory(self._client_factory, self.api_key, self.timeout_s)
        timeout_ms = max(1, int(self.timeout_s * 1000))
        http_options = types.HttpOptions(timeout=timeout_ms)
        return genai.Client(api_key=self.api_key, http_options=http_options)

    def generate_json(self, prompt: str, temperature: float = 0.1) -> dict[str, Any]:
        """Generate and parse a JSON dict from Gemini, retrying on transient failures."""
        if not self.is_available():
            raise AIUnavailableError("AI_UNAVAILABLE: GEMINI_API_KEY or GEMINI_MODEL not set")

        last_exc: Exception | None = None
        attempts = 1 + self.max_retries
        for _ in range(attempts):
            try:
                client = self._build_client()
                resp = client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=temperature,
                        response_mime_type="application/json",
                    ),
                )
                return _parse_json_response(getattr(resp, "text", None))
            except Exception as exc:
                last_exc = exc

        raise AIUnavailableError(f"AI_UNAVAILABLE: {last_exc}") from last_exc


def safe_generate_json(
    prompt: str,
    client: GeminiClient | None = None,
    temperature: float = 0.1,
) -> tuple[dict[str, Any] | None, str | None]:
    """Call GeminiClient.generate_json safely, returning (data, None) or (None, 'AI_UNAVAILABLE')."""
    active_client = client if client is not None else GeminiClient()
    try:
        data = active_client.generate_json(prompt, temperature=temperature)
        return data, None
    except Exception:
        return None, "AI_UNAVAILABLE"
