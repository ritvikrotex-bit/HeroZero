"""Domain enums shared across models, schemas and migrations.

All enums are stored as their string *value* (lowercase) via varchar-backed
columns (native_enum=False), keeping models portable across PostgreSQL and SQLite.
"""
from __future__ import annotations

import enum


class NewsImpact(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class StrategyDirection(str, enum.Enum):
    """Which broker buys and which sells for a hero-zero pair trade."""

    BUY_A_SELL_B = "buy_a_sell_b"
    SELL_A_BUY_B = "sell_a_buy_b"
    CUSTOM = "custom"


class OrderSide(str, enum.Enum):
    BUY = "buy"
    SELL = "sell"


class ExitMethod(str, enum.Enum):
    MANUAL = "manual"            # no computed exit; closed manually / by later engine
    TIME_BASED = "time_based"    # exit at news_time + exit_offset_seconds


class ScheduleStatus(str, enum.Enum):
    """Lifecycle of a generated entry schedule (NOT trade execution state)."""

    PENDING = "pending"        # generated, awaiting its entry window
    SCHEDULED = "scheduled"    # handed to the (future) execution layer
    CANCELLED = "cancelled"    # superseded / disabled before entry
    EXPIRED = "expired"        # entry window passed without execution


# Number of seconds for the common "enter before news" presets.
ENTRY_OFFSET_PRESETS_SECONDS = (30, 60, 120, 300, 600)
