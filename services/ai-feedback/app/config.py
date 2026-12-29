"""All settings come from environment variables (see .env.example at the repo root)."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_group_id: str = "ai-feedback"
    llm_provider: str = "mock"  # mock, gemini or groq
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    llm_timeout_seconds: float = 30.0
    max_retries: int = 3  # waits 1s, 2s, 4s between attempts
    mock_delay_seconds: float = 1.5  # makes the "Generating feedback…" state visible in demos

    @classmethod
    def from_env(cls) -> "Settings":
        env = os.environ.get
        return cls(
            kafka_bootstrap_servers=env("KAFKA_BOOTSTRAP_SERVERS", cls.kafka_bootstrap_servers),
            kafka_group_id=env("KAFKA_GROUP_ID", cls.kafka_group_id),
            llm_provider=env("LLM_PROVIDER", cls.llm_provider).strip().lower(),
            gemini_api_key=env("GEMINI_API_KEY", ""),
            gemini_model=env("GEMINI_MODEL", cls.gemini_model),
            groq_api_key=env("GROQ_API_KEY", ""),
            groq_model=env("GROQ_MODEL", cls.groq_model),
            llm_timeout_seconds=float(env("LLM_TIMEOUT_SECONDS", cls.llm_timeout_seconds)),
            max_retries=int(env("LLM_MAX_RETRIES", cls.max_retries)),
            mock_delay_seconds=float(env("MOCK_DELAY_SECONDS", cls.mock_delay_seconds)),
        )
