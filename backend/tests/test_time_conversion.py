"""Unit tests for the pure timing core — the highest-risk logic in Hero-Zero."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.models.enums import ExitMethod, OrderSide, StrategyDirection
from app.services.scheduling.strategy_logic import resolve_sides
from app.services.scheduling.time_conversion import TimeConversionService as T

NEWS_UTC = datetime(2026, 6, 18, 12, 30, tzinfo=timezone.utc)


def test_to_broker_wall_clock_positive_offset():
    # GMT+2 -> 14:30 local wall clock, naive.
    local = T.to_broker_wall_clock(NEWS_UTC, 120)
    assert local == datetime(2026, 6, 18, 14, 30)
    assert local.tzinfo is None


def test_to_broker_wall_clock_negative_offset():
    # GMT-5 -> 07:30 local.
    assert T.to_broker_wall_clock(NEWS_UTC, -300) == datetime(2026, 6, 18, 7, 30)


def test_to_broker_wall_clock_zero_offset():
    assert T.to_broker_wall_clock(NEWS_UTC, 0) == datetime(2026, 6, 18, 12, 30)


def test_naive_input_assumed_utc():
    naive = datetime(2026, 6, 18, 12, 30)
    assert T.to_broker_wall_clock(naive, 180) == datetime(2026, 6, 18, 15, 30)


@pytest.mark.parametrize(
    "offset_seconds,expected_minute",
    [(30, 29), (60, 29), (120, 28), (300, 25), (600, 20)],
)
def test_compute_entry_time_presets(offset_seconds, expected_minute):
    entry = T.compute_entry_time(NEWS_UTC, offset_seconds)
    # 30s before 12:30 -> 12:29:30; minute-level check for the others.
    if offset_seconds == 30:
        assert entry == datetime(2026, 6, 18, 12, 29, 30, tzinfo=timezone.utc)
    else:
        assert entry == datetime(
            2026, 6, 18, 12, expected_minute, tzinfo=timezone.utc
        )


def test_compute_exit_time_time_based():
    exit_utc = T.compute_exit_time(NEWS_UTC, ExitMethod.TIME_BASED, 300)
    assert exit_utc == datetime(2026, 6, 18, 12, 35, tzinfo=timezone.utc)


def test_compute_exit_time_manual_is_none():
    assert T.compute_exit_time(NEWS_UTC, ExitMethod.MANUAL, None) is None


def test_compute_exit_time_time_based_requires_offset():
    with pytest.raises(ValueError):
        T.compute_exit_time(NEWS_UTC, ExitMethod.TIME_BASED, None)


def test_compute_pair_schedule_full_example():
    """The canonical spec example: 12:30 UTC, 1-min entry, A=GMT+2, B=GMT+3."""
    plan = T.compute_pair_schedule(
        news_time_utc=NEWS_UTC,
        entry_offset_seconds=60,
        exit_method=ExitMethod.TIME_BASED,
        exit_offset_seconds=300,
        broker_a_offset_minutes=120,
        broker_b_offset_minutes=180,
    )
    assert plan.entry_time_utc == datetime(2026, 6, 18, 12, 29, tzinfo=timezone.utc)
    assert plan.exit_time_utc == datetime(2026, 6, 18, 12, 35, tzinfo=timezone.utc)

    # Broker A (GMT+2)
    assert plan.broker_a.server_news_time == datetime(2026, 6, 18, 14, 30)
    assert plan.broker_a.server_entry_time == datetime(2026, 6, 18, 14, 29)
    # Broker B (GMT+3)
    assert plan.broker_b.server_news_time == datetime(2026, 6, 18, 15, 30)
    assert plan.broker_b.server_entry_time == datetime(2026, 6, 18, 15, 29)


def test_resolve_sides_buy_a_sell_b():
    assert resolve_sides(StrategyDirection.BUY_A_SELL_B) == (
        OrderSide.BUY,
        OrderSide.SELL,
    )


def test_resolve_sides_sell_a_buy_b():
    assert resolve_sides(StrategyDirection.SELL_A_BUY_B) == (
        OrderSide.SELL,
        OrderSide.BUY,
    )


def test_resolve_sides_custom_is_unset():
    assert resolve_sides(StrategyDirection.CUSTOM) == (None, None)
