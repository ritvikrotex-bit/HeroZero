"""Integration tests (SQLite) for idempotent entry-schedule generation."""
from __future__ import annotations

from datetime import datetime, timezone

from app.models.enums import ExitMethod, OrderSide, StrategyDirection
from app.services.scheduling.entry_schedule_service import EntryScheduleService
from tests.factories import (
    make_broker,
    make_mapping,
    make_news,
    make_pair,
    make_strategy,
)


def _naive_utc(dt: datetime) -> datetime:
    """Normalize for SQLite, which stores DateTime(timezone=True) as naive.

    (On PostgreSQL these stay tz-aware; the exact tz-aware arithmetic is verified
    in test_time_conversion.py.)
    """
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


async def _full_scenario(session, **strategy_kwargs):
    a = await make_broker(session, "BrokerA", 120)   # GMT+2
    b = await make_broker(session, "BrokerB", 180)   # GMT+3
    pair = await make_pair(session, a, b)
    mapping = await make_mapping(
        session, pair.id, base_symbol="XAUUSD", broker_a_symbol="XAUUSD",
        broker_b_symbol="GOLD",
    )
    news = await make_news(
        session, symbol="XAUUSD",
        utc_time=datetime(2026, 6, 18, 12, 30, tzinfo=timezone.utc),
    )
    strategy = await make_strategy(
        session, pair.id, mapping.id, **strategy_kwargs
    )
    return a, b, pair, mapping, news, strategy


async def test_generate_creates_one_schedule_with_correct_fields(session):
    a, b, pair, mapping, news, strategy = await _full_scenario(
        session,
        direction=StrategyDirection.BUY_A_SELL_B,
        entry_offset_seconds=60,
        exit_method=ExitMethod.TIME_BASED,
        exit_offset_seconds=300,
    )
    svc = EntryScheduleService(session)
    summary = await svc.generate_all()

    assert summary.created == 1
    assert summary.total_active_news == 1
    assert summary.total_enabled_strategies == 1

    schedules = await svc.list_schedules()
    assert len(schedules) == 1
    sched = schedules[0]

    # symbols resolved per broker (never assumed identical)
    assert sched.base_symbol == "XAUUSD"
    assert sched.broker_a_symbol == "XAUUSD"
    assert sched.broker_b_symbol == "GOLD"

    # sides from direction
    assert sched.broker_a_side == OrderSide.BUY
    assert sched.broker_b_side == OrderSide.SELL

    # UTC reference times
    assert _naive_utc(sched.entry_time_utc) == datetime(2026, 6, 18, 12, 29)
    assert _naive_utc(sched.exit_time_utc) == datetime(2026, 6, 18, 12, 35)

    # broker-server wall clocks
    assert sched.broker_a_server_news_time == datetime(2026, 6, 18, 14, 30)
    assert sched.broker_a_server_entry_time == datetime(2026, 6, 18, 14, 29)
    assert sched.broker_b_server_news_time == datetime(2026, 6, 18, 15, 30)
    assert sched.broker_b_server_entry_time == datetime(2026, 6, 18, 15, 29)


async def test_generation_is_idempotent(session):
    await _full_scenario(session, entry_offset_seconds=60)
    svc = EntryScheduleService(session)

    first = await svc.generate_all()
    assert first.created == 1

    second = await svc.generate_all()
    assert second.created == 0
    assert second.updated == 0
    assert second.skipped == 1

    assert len(await svc.list_schedules()) == 1


async def test_regeneration_updates_when_news_time_changes(session):
    _, _, _, _, news, _ = await _full_scenario(session, entry_offset_seconds=60)
    svc = EntryScheduleService(session)
    await svc.generate_all()

    # Move the news 1 hour later and regenerate.
    news.utc_time = datetime(2026, 6, 18, 13, 30, tzinfo=timezone.utc)
    await session.flush()

    summary = await svc.generate_all()
    assert summary.updated == 1
    assert summary.created == 0

    sched = (await svc.list_schedules())[0]
    assert _naive_utc(sched.entry_time_utc) == datetime(2026, 6, 18, 13, 29)


async def test_inactive_news_generates_nothing(session):
    a = await make_broker(session, "BrokerA", 120)
    b = await make_broker(session, "BrokerB", 0)
    pair = await make_pair(session, a, b)
    mapping = await make_mapping(session, pair.id, base_symbol="XAUUSD")
    await make_news(session, symbol="XAUUSD", is_active=False)
    await make_strategy(session, pair.id, mapping.id)

    summary = await EntryScheduleService(session).generate_all()
    assert summary.created == 0
    assert summary.total_active_news == 0


async def test_symbol_mismatch_generates_nothing(session):
    a = await make_broker(session, "BrokerA", 120)
    b = await make_broker(session, "BrokerB", 0)
    pair = await make_pair(session, a, b)
    mapping = await make_mapping(session, pair.id, base_symbol="EURUSD")
    await make_news(session, symbol="XAUUSD")  # different symbol
    await make_strategy(session, pair.id, mapping.id)

    summary = await EntryScheduleService(session).generate_all()
    assert summary.created == 0


async def test_disabled_strategy_is_excluded(session):
    a = await make_broker(session, "BrokerA", 120)
    b = await make_broker(session, "BrokerB", 0)
    pair = await make_pair(session, a, b)
    mapping = await make_mapping(session, pair.id, base_symbol="XAUUSD")
    await make_news(session, symbol="XAUUSD")
    await make_strategy(session, pair.id, mapping.id, is_enabled=False)

    summary = await EntryScheduleService(session).generate_all()
    assert summary.created == 0


async def test_inactive_pair_is_excluded(session):
    a = await make_broker(session, "BrokerA", 120)
    b = await make_broker(session, "BrokerB", 0)
    pair = await make_pair(session, a, b, is_active=False)
    mapping = await make_mapping(session, pair.id, base_symbol="XAUUSD")
    await make_news(session, symbol="XAUUSD")
    await make_strategy(session, pair.id, mapping.id)

    summary = await EntryScheduleService(session).generate_all()
    assert summary.created == 0
