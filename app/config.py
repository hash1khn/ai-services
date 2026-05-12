from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Coordinator Agent ---
    coordinator_internal_api_key: str = ""
    hrmony_backend_url: str = "http://localhost:3001"
    webhook_base_url: str = "http://localhost:8001"
    google_client_id: str = ""
    google_client_secret: str = ""
    redis_url: str = "redis://localhost:6379"
    token_ttl_hours: int = 72

    # Deprecated brevo fields — kept so existing .env files don't break on startup.
    brevo_api_key: str | None = None
    brevo_sender_email: str | None = None
    brevo_sender_name: str | None = None

    # --- Resume Screening ---
    openrouter_api_key: SecretStr | None = None
    openrouter_model: str = "openai/gpt-oss-120b"
    openrouter_fallback_model: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    resume_screening_internal_api_key: SecretStr | None = None
    max_upload_bytes: int = Field(default=5 * 1024 * 1024, ge=1)
    http_connect_timeout_seconds: float = 10.0
    http_read_timeout_seconds: float = 120.0
    openrouter_http_referer: str = ""
    openrouter_x_title: str = "resume-screening"

    # --- Shared ---
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()


# Singleton alias used by coordinator services (`from app.config import settings`).
settings = get_settings()
