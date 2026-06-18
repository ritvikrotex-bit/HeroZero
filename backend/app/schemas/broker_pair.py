"""API contract for broker pairs."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BrokerPairBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120, examples=["IC Markets / Exness"])
    broker_a_id: uuid.UUID
    broker_b_id: uuid.UUID
    is_active: bool = True

    @model_validator(mode="after")
    def _distinct_brokers(self) -> "BrokerPairBase":
        if self.broker_a_id == self.broker_b_id:
            raise ValueError("broker_a_id and broker_b_id must be different")
        return self


class BrokerPairCreate(BrokerPairBase):
    pass


class BrokerPairUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    broker_a_id: uuid.UUID | None = None
    broker_b_id: uuid.UUID | None = None
    is_active: bool | None = None


class BrokerSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    server: str
    server_utc_offset_minutes: int


class BrokerPairRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    broker_a_id: uuid.UUID
    broker_b_id: uuid.UUID
    is_active: bool
    broker_a: BrokerSummary
    broker_b: BrokerSummary
    created_at: datetime
    updated_at: datetime
