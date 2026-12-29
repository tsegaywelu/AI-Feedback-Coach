from ..config import Settings
from .base import LLMError, LLMProvider
from .gemini import GeminiProvider
from .groq import GroqProvider
from .mock import MockProvider

__all__ = ["LLMError", "LLMProvider", "get_provider"]


def get_provider(settings: Settings) -> LLMProvider:
    """Picks the provider named in LLM_PROVIDER."""
    if settings.llm_provider == "gemini":
        return GeminiProvider(settings.gemini_api_key, settings.gemini_model, settings.llm_timeout_seconds)
    if settings.llm_provider == "groq":
        return GroqProvider(settings.groq_api_key, settings.groq_model, settings.llm_timeout_seconds)
    if settings.llm_provider == "mock":
        return MockProvider(settings.mock_delay_seconds)
    raise ValueError(f"Unknown LLM_PROVIDER {settings.llm_provider!r}. Use mock, gemini or groq.")
