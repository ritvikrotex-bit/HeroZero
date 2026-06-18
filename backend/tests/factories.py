"""Async helpers to build intelligence-layer scenarios in tests."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.broker import Broker, BrokerStatus
from app.models.enums import ExitMethod, StrategyDirection
from app.schemas.broker_pair import BrokerPairCreate
from app.schemas.news_event import NewsEventCreate
from app.schemas.strategy import StrategyCreate
from app.schemas.symbol_mapping import SymbolMappingCreate
from app.services.broker_pair_service import BrokerPairService
from app.services.news_service import NewsService
from app.services.strategy_service import StrategyService
from app.services.symbol_mapping_service import SymbolMappingService


async def make_broker(
    session: AsyncSession, name: str, offset_minutes: int
) -> Broker:
    broker = Broker(
        name=name,
        mt5_login=f"login-{name}",
        password_encrypted="enc",
        server=f"{name}-Server",
        leverage=100,
        server_utc_offset_minutes=offset_minutes,
        status=BrokerStatus.INACTIVE,
    )
    session.add(broker)
    await session.flush()
    return broker


async def make_pair(
    session: AsyncSession,
    broker_a: Broker,
    broker_b: Broker,
    *,
    name: str = "Pair",
    is_active: bool = True,
):
    return await BrokerPairService(session).create_pair(
        BrokerPairCreate(
            name=name,
            broker_a_id=broker_a.id,
            broker_b_id=broker_b.id,
            is_active=is_active,
        )
    )


async def make_mapping(
    session: AsyncSession,
    broker_pair_id: uuid.UUID,
    *,
    base_symbol: str = "XAUUSD",
    broker_a_symbol: str = "XAUUSD",
    broker_b_symbol: str = "GOLD",
    is_active: bool = True,
):
    return await SymbolMappingService(session).create_mapping(
        SymbolMappingCreate(
            broker_pair_id=broker_pair_id,
            base_symbol=base_symbol,
            broker_a_symbol=broker_a_symbol,
            broker_b_symbol=broker_b_symbol,
            is_active=is_active,
        )
    )


async def make_news(
    session: AsyncSession,
    *,
    symbol: str = "XAUUSD",
    name: str = "NFP",
    category: str = "NFP",
    utc_time: datetime | None = None,
    is_active: bool = True,
):
    return await NewsService(session).create_news(
        NewsEventCreate(
            name=name,
            impact="high",
            category=category,
            symbol=symbol,
            utc_time=utc_time or datetime(2026, 6, 18, 12, 30, tzinfo=timezone.utc),
            is_active=is_active,
        )
    )


async def make_strategy(
    session: AsyncSession,
    broker_pair_id: uuid.UUID,
    symbol_mapping_id: uuid.UUID,
    *,
    name: str = "Strat",
    direction: StrategyDirection = StrategyDirection.BUY_A_SELL_B,
    entry_offset_seconds: int = 60,
    exit_method: ExitMethod = ExitMethod.MANUAL,
    exit_offset_seconds: int | None = None,
    is_enabled: bool = True,
):
    return await StrategyService(session).create_strategy(
        StrategyCreate(
            name=name,
            broker_pair_id=broker_pair_id,
            symbol_mapping_id=symbol_mapping_id,
            direction=direction,
            entry_offset_seconds=entry_offset_seconds,
            exit_method=exit_method,
            exit_offset_seconds=exit_offset_seconds,
            is_enabled=is_enabled,
        )
    )
