"""API contract for generated entry schedules (read-only 'prepared trades')."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import (
    ExitMethod,
    OrderSide,
    ScheduleStatus,
    StrategyDirection,
)


class EntryScheduleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    news_event_id: uuid.UUID
    strategy_id: uuid.UUID
    broker_pair_id: uuid.UUID

    direction: StrategyDirection
    base_symbol: str
    entry_offset_seconds: int
    exit_method: ExitMethod
    exit_offset_seconds: int | None

    broker_a_id: uuid.UUID
    broker_a_symbol: str
    broker_a_side: OrderSide | None
    broker_a_utc_offset_minutes: int
    broker_a_server_news_time: datetime
    broker_a_server_entry_time: datetime

    broker_b_id: uuid.UUID
    broker_b_symbol: str
    broker_b_side: OrderSide | None
    broker_b_utc_offset_minutes: int
    broker_b_server_news_time: datetime
    broker_b_server_entry_time: datetime

    news_time_utc: datetime
    entry_time_utc: datetime
    exit_time_utc: datetime | None

    status: ScheduleStatus
    created_at: datetime
    updated_at: datetime


class GenerateSchedulesResult(BaseModel):
    """Summary returned by the schedule-generation endpoint / job."""

    created: int
    updated: int
    skipped: int
    total_active_news: int
    total_enabled_strategies: int
