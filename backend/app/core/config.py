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
        # Local dev default: a SQLite file — no external database to install/run.
        # Production sets DATABASE_URL to Postgres, e.g.
        #   postgresql+psycopg://user:pass@host:5432/herozero
        default="sqlite+aiosqlite:///./herozero.db",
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

    # Execution layer. "mock" works without MT5; "zmq" talks to real MQL5 EAs.
    execution_transport: str = Field(default="mock", alias="EXECUTION_TRANSPORT")
    zmq_bind_address: str = Field(default="tcp://*:5555", alias="ZMQ_BIND_ADDRESS")
    zmq_request_timeout_ms: int = Field(default=5000, alias="ZMQ_REQUEST_TIMEOUT_MS")
    default_order_volume: float = Field(default=0.01, alias="DEFAULT_ORDER_VOLUME")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
