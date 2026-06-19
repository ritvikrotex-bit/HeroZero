"""Execution tests (SQLite + mock transport): the BUY A / SELL B MVP path."""
from __future__ import annotations

import pytest

from app.models.enums import (
    ExecutionStatus,
    OrderSide,
    ScheduleStatus,
    StrategyDirection,
)
from app.services.exceptions import DomainValidationError
from app.services.execution.execution_service import ExecutionService
from app.services.execution.mock_transport import MockExecutionTransport
from app.services.scheduling.entry_schedule_service import EntryScheduleService
from tests.factories import (
    make_broker,
    make_mapping,
    make_news,
    make_pair,
    make_strategy,
)


async def _make_schedule(
    session,
    *,
    direction: StrategyDirection = StrategyDirection.BUY_A_SELL_B,
    a_symbol: str = "XAUUSD",
    b_symbol: str = "GOLD",
):
    a = await make_broker(session, "BrokerA", 120)
    b = await make_broker(session, "BrokerB", 180)
    pair = await make_pair(session, a, b)
    mapping = await make_mapping(
        session, pair.id, base_symbol="XAUUSD",
        broker_a_symbol=a_symbol, broker_b_symbol=b_symbol,
    )
    await make_news(session, symbol="XAUUSD")
    await make_strategy(session, pair.id, mapping.id, direction=direction)
    summary = await EntryScheduleService(session).generate_all()
    assert summary.created == 1
    return (await EntryScheduleService(session).list_schedules())[0]


def _svc(session) -> ExecutionService:
    return ExecutionService(session, MockExecutionTransport(latency_ms=0))


async def test_execute_opens_buy_a_and_sell_b(session):
    schedule = await _make_schedule(session)
    svc = _svc(session)

    result_schedule, legs = await svc.execute_schedule(
        schedule.id, volume=0.05, deviation_points=20
    )

    assert result_schedule.status == ScheduleStatus.EXECUTED
    assert len(legs) == 2
    leg_a, leg_b = legs

    assert leg_a.broker_role == "a"
    assert leg_a.side == OrderSide.BUY
    assert leg_a.symbol == "XAUUSD"
    assert leg_a.status == ExecutionStatus.FILLED
    assert leg_a.ticket is not None and leg_a.price is not None
    assert leg_a.volume == 0.05

    assert leg_b.broker_role == "b"
    assert leg_b.side == OrderSide.SELL
    assert leg_b.symbol == "GOLD"
    assert leg_b.status == ExecutionStatus.FILLED


async def test_execute_sell_a_buy_b_direction(session):
    schedule = await _make_schedule(session, direction=StrategyDirection.SELL_A_BUY_B)
    _, legs = await _svc(session).execute_schedule(
        schedule.id, volume=0.01, deviation_points=20
    )
    assert legs[0].side == OrderSide.SELL
    assert legs[1].side == OrderSide.BUY


async def test_partial_rejection_marks_schedule_failed(session):
    schedule = await _make_schedule(session)
    # Reject the broker B leg (symbol GOLD); broker A (XAUUSD) still fills.
    svc = ExecutionService(
        session, MockExecutionTransport(latency_ms=0, reject_symbols={"GOLD"})
    )
    result_schedule, legs = await svc.execute_schedule(
        schedule.id, volume=0.01, deviation_points=20
    )
    assert result_schedule.status == ScheduleStatus.FAILED
    assert legs[0].status == ExecutionStatus.FILLED
    assert legs[1].status == ExecutionStatus.REJECTED
    assert legs[1].error_message


async def test_double_execute_is_blocked(session):
    schedule = await _make_schedule(session)
    svc = _svc(session)
    await svc.execute_schedule(schedule.id, volume=0.01, deviation_points=20)
    with pytest.raises(DomainValidationError):
        await svc.execute_schedule(schedule.id, volume=0.01, deviation_points=20)


async def test_custom_direction_cannot_execute(session):
    schedule = await _make_schedule(session, direction=StrategyDirection.CUSTOM)
    with pytest.raises(DomainValidationError):
        await _svc(session).execute_schedule(
            schedule.id, volume=0.01, deviation_points=20
        )


async def test_close_schedule_closes_filled_legs(session):
    schedule = await _make_schedule(session)
    svc = _svc(session)
    await svc.execute_schedule(schedule.id, volume=0.01, deviation_points=20)

    _, closed = await svc.close_schedule(schedule.id)
    assert len(closed) == 2
    assert all(e.status == ExecutionStatus.CLOSED for e in closed)
    assert all(e.close_price is not None for e in closed)


async def test_close_without_fills_raises(session):
    schedule = await _make_schedule(session)
    with pytest.raises(DomainValidationError):
        await _svc(session).close_schedule(schedule.id)


async def test_list_executions_filter_by_schedule(session):
    schedule = await _make_schedule(session)
    svc = _svc(session)
    await svc.execute_schedule(schedule.id, volume=0.01, deviation_points=20)

    items = await svc.list_executions(entry_schedule_id=schedule.id)
    assert len(items) == 2
