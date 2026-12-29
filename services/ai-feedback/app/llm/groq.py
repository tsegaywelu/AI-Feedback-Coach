"""Groq through its OpenAI-compatible chat completions API, in JSON mode."""

import json

import httpx

from .base import LLMError

URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqProvider:
    def __init__(self, api_key: str, model: str, timeout: float = 30.0, client: httpx.Client | None = None):
        if not api_key:
            raise ValueError("GROQ_API_KEY is not set")
        self.model_name = model
        self._api_key = api_key
        self._client = client or httpx.Client(timeout=timeout)

    def complete_json(self, system_prompt: str, user_prompt: str) -> dict:
        body = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        }
        try:
            response = self._client.post(URL, headers={"Authorization": f"Bearer {self._api_key}"}, json=body)
        except httpx.HTTPError as exc:
            raise LLMError(f"Groq request failed: {type(exc).__name__}") from exc

        if response.status_code != 200:
            raise LLMError(f"Groq returned HTTP {response.status_code}: {response.text[:200]}")
        try:
            return json.loads(response.json()["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMError("Groq reply was not valid JSON") from exc
