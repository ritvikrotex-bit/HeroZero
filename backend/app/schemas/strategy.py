"""API contract for strategies."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ExitMethod, StrategyDirection


class StrategyBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120, examples=["XAU NFP Hero-Zero"])
    broker_pair_id: uuid.UUID
    symbol_mapping_id: uuid.UUID
    direction: StrategyDirection = Field(..., examples=[StrategyDirection.BUY_A_SELL_B])
    entry_offset_seconds: int = Field(
        ..., ge=0, le=86_400, examples=[60], description="Seconds before news to enter"
    )
    exit_method: ExitMethod = ExitMethod.MANUAL
    exit_offset_seconds: int | None = Field(
        default=None, ge=0, le=86_400, description="Required when exit_method=time_based"
    )
    is_enabled: bool = True

    @model_validator(mode="after")
    def _validate_exit(self) -> "StrategyBase":
        if self.exit_method == ExitMethod.TIME_BASED and self.exit_offset_seconds is None:
            raise ValueError(
                "exit_offset_seconds is required when exit_method is 'time_based'"
            )
        if self.exit_method == ExitMethod.MANUAL and self.exit_offset_seconds is not None:
            raise ValueError(
                "exit_offset_seconds must be empty when exit_method is 'manual'"
            )
        return self


class StrategyCreate(StrategyBase):
    pass


class StrategyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    symbol_mapping_id: uuid.UUID | None = None
    direction: StrategyDirection | None = None
    entry_offset_seconds: int | None = Field(default=None, ge=0, le=86_400)
    exit_method: ExitMethod | None = None
    exit_offset_seconds: int | None = Field(default=None, ge=0, le=86_400)
    is_enabled: bool | None = None


class StrategyRead(StrategyBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
