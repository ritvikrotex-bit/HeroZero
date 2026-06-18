"""API contract for brokers. Secrets (password) are accepted but never returned."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.broker import BrokerStatus


class BrokerBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120, examples=["IC Markets Live"])
    mt5_login: str = Field(..., min_length=1, max_length=64, examples=["51234567"])
    server: str = Field(..., min_length=1, max_length=255, examples=["ICMarkets-Live01"])
    leverage: int = Field(default=100, ge=1, le=10000, examples=[500])
    # Broker/MT5 server clock offset from UTC, in minutes (e.g. GMT+2 -> 120).
    server_utc_offset_minutes: int = Field(
        default=0, ge=-720, le=840, examples=[120]
    )


class BrokerCreate(BrokerBase):
    password: str = Field(..., min_length=1, max_length=256, examples=["s3cr3t-pw"])


class BrokerUpdate(BaseModel):
    """All fields optional — partial update."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    mt5_login: str | None = Field(default=None, min_length=1, max_length=64)
    password: str | None = Field(default=None, min_length=1, max_length=256)
    server: str | None = Field(default=None, min_length=1, max_length=255)
    leverage: int | None = Field(default=None, ge=1, le=10000)
    server_utc_offset_minutes: int | None = Field(default=None, ge=-720, le=840)
    status: BrokerStatus | None = None


class BrokerRead(BrokerBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: BrokerStatus
    created_at: datetime
    updated_at: datetime


class BrokerConnectionResult(BaseModel):
    """Result of a (mock) MT5 connection test."""

    broker_id: uuid.UUID
    connected: bool
    status: BrokerStatus
    message: str
    server_time: datetime | None = None
    balance: float | None = None
    equity: float | None = None
    free_margin: float | None = None
    latency_ms: float | None = None
