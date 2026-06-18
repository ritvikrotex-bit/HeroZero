"""API contract for news events."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import NewsImpact


class NewsEventBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120, examples=["Non-Farm Payrolls"])
    impact: NewsImpact = Field(..., examples=[NewsImpact.HIGH])
    category: str = Field(..., min_length=1, max_length=80, examples=["NFP"])
    symbol: str = Field(..., min_length=1, max_length=40, examples=["XAUUSD"])
    utc_time: datetime = Field(..., examples=["2026-06-18T12:30:00Z"])
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool = True


class NewsEventCreate(NewsEventBase):
    pass


class NewsEventUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    impact: NewsImpact | None = None
    category: str | None = Field(default=None, min_length=1, max_length=80)
    symbol: str | None = Field(default=None, min_length=1, max_length=40)
    utc_time: datetime | None = None
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None


class NewsEventRead(NewsEventBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
