"""API contract for symbol mappings."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SymbolMappingBase(BaseModel):
    broker_pair_id: uuid.UUID
    base_symbol: str = Field(..., min_length=1, max_length=40, examples=["XAUUSD"])
    broker_a_symbol: str = Field(..., min_length=1, max_length=40, examples=["XAUUSD"])
    broker_b_symbol: str = Field(..., min_length=1, max_length=40, examples=["GOLD"])
    is_active: bool = True


class SymbolMappingCreate(SymbolMappingBase):
    pass


class SymbolMappingUpdate(BaseModel):
    base_symbol: str | None = Field(default=None, min_length=1, max_length=40)
    broker_a_symbol: str | None = Field(default=None, min_length=1, max_length=40)
    broker_b_symbol: str | None = Field(default=None, min_length=1, max_length=40)
    is_active: bool | None = None


class SymbolMappingRead(SymbolMappingBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
