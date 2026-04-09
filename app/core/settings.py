from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "Personal Finance Copilot"
    api_prefix: str = "/api"
    database_url: str = (
        "postgresql+psycopg://finance:finance@localhost:5433/finance_assistant"
    )
    database_echo: bool = False
    auto_init_db: bool = True
    verification_token_secret: str = "finance-assistant-dev-secret"
    verification_token_ttl_minutes: int = Field(default=30, ge=1)
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    openai_tts_model: str = "gpt-4o-mini-tts"
    openai_tts_voice: str = "alloy"
    embedding_dimensions: int = Field(default=1536, ge=8)
    media_dir: Path = Field(default=BASE_DIR / "data")
    frontend_dist_dir: Path = Field(default=BASE_DIR / "frontend" / "dist")

    @property
    def generated_audio_dir(self) -> Path:
        return self.media_dir / "generated_audio"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    settings.generated_audio_dir.mkdir(parents=True, exist_ok=True)
    return settings
