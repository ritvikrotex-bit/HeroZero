"""Validation tests for broker-pair and strategy services."""
from __future__ import annotations

import uuid

import pytest

from app.models.enums import ExitMethod, StrategyDirection
from app.schemas.broker_pair import BrokerPairCreate
from app.schemas.strategy import StrategyCreate
from app.services.broker_pair_service import BrokerPairService
from app.services.exceptions import DomainValidationError, EntityNotFoundError
from app.services.strategy_service import StrategyService
from tests.factories import make_broker, make_mapping, make_pair


async def test_pair_requires_distinct_brokers(session):
    a = await make_broker(session, "A", 0)
    # Enforced at the Pydantic schema boundary (defense-in-depth before the
    # service layer, which also guards via DomainValidationError).
    with pytest.raises(ValueError):
        BrokerPairCreate(name="bad", broker_a_id=a.id, broker_b_id=a.id)


async def test_pair_requires_existing_brokers(session):
    a = await make_broker(session, "A", 0)
    with pytest.raises(EntityNotFoundError):
        await BrokerPairService(session).create_pair(
            BrokerPairCreate(name="bad", broker_a_id=a.id, broker_b_id=uuid.uuid4())
        )


async def test_strategy_mapping_must_belong_to_pair(session):
    a = await make_broker(session, "A", 0)
    b = await make_broker(session, "B", 60)
    c = await make_broker(session, "C", 120)
    d = await make_broker(session, "D", 180)
    pair1 = await make_pair(session, a, b, name="pair1")
    pair2 = await make_pair(session, c, d, name="pair2")
    mapping_of_pair2 = await make_mapping(session, pair2.id, base_symbol="XAUUSD")

    with pytest.raises(DomainValidationError):
        await StrategyService(session).create_strategy(
            StrategyCreate(
                name="cross",
                broker_pair_id=pair1.id,
                symbol_mapping_id=mapping_of_pair2.id,  # belongs to pair2!
                direction=StrategyDirection.BUY_A_SELL_B,
                entry_offset_seconds=60,
            )
        )


async def test_strategy_time_based_requires_exit_offset(session):
    a = await make_broker(session, "A", 0)
    b = await make_broker(session, "B", 60)
    pair = await make_pair(session, a, b)
    mapping = await make_mapping(session, pair.id, base_symbol="XAUUSD")

    # Pydantic enforces this at the schema boundary.
    with pytest.raises(ValueError):
        StrategyCreate(
            name="bad-exit",
            broker_pair_id=pair.id,
            symbol_mapping_id=mapping.id,
            direction=StrategyDirection.BUY_A_SELL_B,
            entry_offset_seconds=60,
            exit_method=ExitMethod.TIME_BASED,
            exit_offset_seconds=None,
        )


async def test_strategy_happy_path(session):
    a = await make_broker(session, "A", 0)
    b = await make_broker(session, "B", 60)
    pair = await make_pair(session, a, b)
    mapping = await make_mapping(session, pair.id, base_symbol="XAUUSD")

    strategy = await StrategyService(session).create_strategy(
        StrategyCreate(
            name="ok",
            broker_pair_id=pair.id,
            symbol_mapping_id=mapping.id,
            direction=StrategyDirection.SELL_A_BUY_B,
            entry_offset_seconds=120,
            exit_method=ExitMethod.TIME_BASED,
            exit_offset_seconds=300,
        )
    )
    assert strategy.id is not None
    assert strategy.direction == StrategyDirection.SELL_A_BUY_B
