"""Application configuration loaded from environment variables with safe local defaults."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Typed runtime configuration. Never hard-code secrets or API keys."""

    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "ResumeForge AI"
    app_version: str = "1.0.0"
    app_env: str = "development"
    log_level: str = "INFO"

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000

    database_url: str = Field(
        default=f"sqlite:///{(BACKEND_DIR / 'data' / 'resumeforge.db').as_posix()}"
    )

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Optional Google Gemini API configuration (from .env or local Settings page)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_timeout_seconds: int = Field(default=45, ge=5, le=180)

    max_job_description_chars: int = Field(default=30000, ge=1000, le=100000)
    max_text_input_chars: int = Field(default=20000, ge=500, le=100000)

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
        return origins or ["http://localhost:5173", "http://127.0.0.1:5173"]

    @property
    def sqlite_db_path(self) -> str | None:
        if self.database_url.startswith("sqlite:///"):
            raw = self.database_url[len("sqlite:///") :]
            if raw == ":memory:":
                return ":memory:"
            return str(Path(raw).resolve())
        return None


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
