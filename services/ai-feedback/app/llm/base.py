from typing import Protocol


class LLMError(Exception):
    """The provider failed (network error, HTTP error, or a reply that is not JSON)."""


class LLMProvider(Protocol):
    """Every provider has the same two members, so switching providers is a config change."""

    model_name: str

    def complete_json(self, system_prompt: str, user_prompt: str) -> dict: ...
