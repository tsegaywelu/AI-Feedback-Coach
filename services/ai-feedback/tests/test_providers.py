"""Provider tests use httpx.MockTransport, so no real API is called and no key is needed."""

import json

import httpx
import pytest

from app.config import Settings
from app.llm import get_provider
from app.llm.base import LLMError
from app.llm.gemini import GeminiProvider
from app.llm.groq import GroqProvider
from app.llm.mock import MockProvider


def client_returning(status: int, body: dict, seen: list | None = None) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json=body)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_gemini_parses_json_reply_and_sends_key_in_header():
    seen = []
    body = {"candidates": [{"content": {"parts": [{"text": json.dumps({"ok": True})}]}}]}
    provider = GeminiProvider("test-key", "gemini-test", client=client_returning(200, body, seen))

    assert provider.complete_json("system", "user") == {"ok": True}
    assert seen[0].headers["x-goog-api-key"] == "test-key"
    assert "test-key" not in str(seen[0].url)
    assert "gemini-test:generateContent" in str(seen[0].url)


def test_gemini_http_error_becomes_llm_error():
    provider = GeminiProvider(
        "k", "missing-model", client=client_returning(404, {"error": {"message": "model not found"}})
    )
    with pytest.raises(LLMError, match="404"):
        provider.complete_json("s", "u")


def test_groq_parses_json_reply():
    body = {"choices": [{"message": {"content": json.dumps({"ok": True})}}]}
    provider = GroqProvider("k", "llama", client=client_returning(200, body))
    assert provider.complete_json("s", "u") == {"ok": True}


def test_non_json_reply_becomes_llm_error():
    body = {"choices": [{"message": {"content": "Sure! Here is your feedback..."}}]}
    provider = GroqProvider("k", "llama", client=client_returning(200, body))
    with pytest.raises(LLMError):
        provider.complete_json("s", "u")


def test_provider_is_chosen_by_config():
    assert isinstance(get_provider(Settings(llm_provider="mock")), MockProvider)
    assert isinstance(get_provider(Settings(llm_provider="gemini", gemini_api_key="k")), GeminiProvider)
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        get_provider(Settings(llm_provider="gemini"))
    with pytest.raises(ValueError, match="Unknown"):
        get_provider(Settings(llm_provider="other"))
