"""Google Gemini through its REST API (generateContent), asking for a JSON reply."""

import json

import httpx

from .base import LLMError

BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


class GeminiProvider:
    def __init__(self, api_key: str, model: str, timeout: float = 30.0, client: httpx.Client | None = None):
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set")
        self.model_name = model
        self._api_key = api_key
        self._client = client or httpx.Client(timeout=timeout)

    def complete_json(self, system_prompt: str, user_prompt: str) -> dict:
        body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
        try:
            response = self._client.post(
                f"{BASE_URL}/models/{self.model_name}:generateContent",
                headers={"x-goog-api-key": self._api_key},  # header, so the key never appears in URLs or logs
                json=body,
            )
        except httpx.HTTPError as exc:
            raise LLMError(f"Gemini request failed: {type(exc).__name__}") from exc

        if response.status_code != 200:
            raise LLMError(f"Gemini returned HTTP {response.status_code}: {_error_text(response)}")
        try:
            text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMError("Gemini reply was not valid JSON") from exc


def _error_text(response: httpx.Response) -> str:
    try:
        return str(response.json()["error"]["message"])[:200]
    except (ValueError, KeyError, TypeError):
        return response.text[:200]
