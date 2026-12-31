"""
Configuration for Samanta AI backend.

All configuration is loaded from environment variables (and a local .env file
during development). No secrets are hard-coded anywhere in this project.
"""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _BACKEND_ROOT.parent
_DEFAULT_GUIDELINES_PATH = _REPO_ROOT / "data" / "guidelines" / "guidelines.json"
_BACKEND_ENV_FILE = _BACKEND_ROOT / ".env"


class Settings(BaseSettings):
    # --- AI provider ---
    # mock/deterministic -> offline deterministic checks
    # groq               -> Groq via langchain-groq (primary provider)
    # llm                -> legacy OpenAI-compatible Chat Completions adapter
    AI_PROVIDER: str = "groq"

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_TIMEOUT_SECONDS: int = 30
    GROQ_MAX_RETRIES: int = 2
    # gpt-oss models spend completion tokens on reasoning before emitting the
    # strict JSON payload; 2048 truncates normal responses and causes Groq
    # json_validate_failed errors. 8192 leaves headroom while stopping far
    # below the model's context limit.
    GROQ_MAX_TOKENS: int = 8192

    # Legacy OpenAI-compatible provider (retained for backwards compatibility)
    LLM_API_KEY: str = ""
    LLM_API_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_TIMEOUT_SECONDS: int = 30

    # --- Privacy-safe observability (LangSmith) ---
    LANGSMITH_TRACING: bool = False
    LANGSMITH_API_KEY: str = ""
    LANGSMITH_PROJECT: str = "samanta-ai"
    LANGSMITH_ENDPOINT: str = "https://api.smith.langchain.com"

    # --- Database ---
    DATABASE_URL: str = "sqlite:///./samanta.db"

    # --- CORS ---
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- Uploads and limits ---
    MAX_UPLOAD_SIZE_MB: int = 10
    MAX_TEXT_LENGTH: int = 100_000
    MAX_PDF_PAGES: int = 50
    PDF_PROCESSING_TIMEOUT_SECONDS: int = 30
    AI_PROCESSING_TIMEOUT_SECONDS: int = 120

    # --- Report access and retention ---
    REPORT_TTL_HOURS: int = 24
    CLEANUP_INTERVAL_SECONDS: int = 3600

    # --- Rate limiting ---
    RATE_LIMIT_ANALYZE_PER_MINUTE: int = 10
    RATE_LIMIT_GENERAL_PER_MINUTE: int = 120
    RATE_LIMIT_ENABLED: bool = True

    # --- Guidelines ---
    GUIDELINES_PATH: str = str(_DEFAULT_GUIDELINES_PATH)

    # --- Logging ---
    LOG_LEVEL: str = "INFO"

    # Resolve backend/.env from this file so local settings load consistently
    # regardless of the process working directory. Environment variables still
    # take precedence over values in the env file.
    model_config = SettingsConfigDict(
        env_file=str(_BACKEND_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def requested_provider(self) -> str:
        value = self.AI_PROVIDER.strip().lower()
        if value in {"mock", "deterministic"}:
            return "deterministic"
        if value == "groq":
            return "groq"
        if value == "llm":
            return "legacy_llm"
        return "unknown"

    @property
    def is_demo_mode(self) -> bool:
        """True when the deterministic provider will be used for a new analysis."""
        return self.requested_provider == "deterministic"

    @property
    def active_model_name(self) -> str:
        if self.requested_provider == "groq":
            return self.GROQ_MODEL
        if self.requested_provider == "legacy_llm":
            return self.LLM_MODEL
        return "deterministic-rules-v1"

    @property
    def langsmith_enabled(self) -> bool:
        return bool(self.LANGSMITH_TRACING and self.LANGSMITH_API_KEY.strip())


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance so we don't re-parse the environment repeatedly."""
    return Settings()
