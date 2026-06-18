"""Application configuration loaded from environment / .env."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Hero-Zero Cross Broker News Trading System"
    api_v1_prefix: str = "/api/v1"

    database_url: str = Field(
        default="postgresql+psycopg://herozero:herozero@localhost:5432/herozero",
        alias="DATABASE_URL",
    )
    secret_encryption_key: str = Field(
        default="CHANGE_ME_generate_a_fernet_key",
        alias="SECRET_ENCRYPTION_KEY",
    )
    frontend_origin: str = Field(
        default="http://localhost:5173",
        alias="FRONTEND_ORIGIN",
    )

    # Background schedule generation (entry schedules only — never executes trades).
    scheduler_enabled: bool = Field(default=False, alias="SCHEDULER_ENABLED")
    scheduler_interval_seconds: int = Field(
        default=60, alias="SCHEDULER_INTERVAL_SECONDS"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
