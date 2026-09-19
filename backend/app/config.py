"""
Configuration for Samanta AI backend.

All configuration is loaded from environment variables (and a local .env file
during development). No secrets are hard-coded anywhere in this project.
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- AI provider ---
    AI_PROVIDER: str = "mock"  # "mock" (offline demo) or "llm" (real API)
    LLM_API_KEY: str = ""
    LLM_API_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_TIMEOUT_SECONDS: int = 30

    # --- Database ---
    DATABASE_URL: str = "sqlite:///./samanta.db"

    # --- CORS ---
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- Uploads ---
    MAX_UPLOAD_SIZE_MB: int = 10

    # --- Logging ---
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def is_demo_mode(self) -> bool:
        """
        Samanta AI runs in DEMO MODE whenever a real LLM is not configured.
        This lets the full workflow be demonstrated without spending money
        on an API, per project requirements.
        """
        return self.AI_PROVIDER.lower() != "llm" or not self.LLM_API_KEY.strip()


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance so we don't re-parse the environment repeatedly."""
    return Settings()
