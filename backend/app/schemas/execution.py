"""API contract for the execution layer."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ExecutionStatus, OrderSide, ScheduleStatus


class ExecuteRequest(BaseModel):
    """Trigger execution of an entry schedule's two legs."""

    volume: float = Field(
        default=0.01,
        gt=0,
        le=100,
        description="Lot size per leg (fixed for MVP; risk/lot scaling is a later phase)",
    )
    deviation_points: int = Field(
        default=20, ge=0, le=10_000, description="Max price slippage in points"
    )


class OrderExecutionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    entry_schedule_id: uuid.UUID
    broker_id: uuid.UUID
    broker_role: str
    symbol: str
    side: OrderSide
    volume: float
    status: ExecutionStatus
    request_id: str
    ticket: int | None
    price: float | None
    close_price: float | None
    error_message: str | None
    completed_at: datetime | None
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ExecutionResult(BaseModel):
    """Outcome of executing (or closing) a schedule: both legs + roll-up status."""

    entry_schedule_id: uuid.UUID
    schedule_status: ScheduleStatus
    legs: list[OrderExecutionRead]


class TransportStatus(BaseModel):
    """Live execution-transport readiness — check before arming a schedule."""

    transport: str = Field(description='Active transport, e.g. "mock" or "zmq"')
    connected_brokers: list[str] | None = Field(
        default=None,
        description=(
            "Broker ids with a connected EA, or null when the transport cannot "
            "report connectivity (mock — all brokers assumed reachable)"
        ),
    )
