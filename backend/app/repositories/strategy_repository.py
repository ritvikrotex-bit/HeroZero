"""Data-access layer for strategies."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.broker_pair import BrokerPair
from app.models.strategy import Strategy
from app.models.symbol_mapping import SymbolMapping


class StrategyRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    def _loaded(self, stmt):
        """Eager-load pair (+ both brokers) and symbol mapping."""
        return stmt.options(
            selectinload(Strategy.broker_pair).selectinload(BrokerPair.broker_a),
            selectinload(Strategy.broker_pair).selectinload(BrokerPair.broker_b),
            selectinload(Strategy.symbol_mapping),
        )

    async def list(self) -> Sequence[Strategy]:
        stmt = self._loaded(select(Strategy).order_by(Strategy.created_at.desc()))
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get(self, strategy_id: uuid.UUID) -> Strategy | None:
        stmt = self._loaded(select(Strategy).where(Strategy.id == strategy_id))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_enabled_for_symbol(self, base_symbol: str) -> Sequence[Strategy]:
        """Enabled strategies whose active mapping + active pair match a symbol.

        This is the core join the scheduler uses to decide which strategies a
        news event applies to (matching on the canonical base symbol).
        """
        stmt = self._loaded(
            select(Strategy)
            .join(Strategy.symbol_mapping)
            .join(Strategy.broker_pair)
            .where(
                Strategy.is_enabled.is_(True),
                SymbolMapping.base_symbol == base_symbol,
                SymbolMapping.is_active.is_(True),
                BrokerPair.is_active.is_(True),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def add(self, strategy: Strategy) -> Strategy:
        self.session.add(strategy)
        await self.session.flush()
        reloaded = await self.get(strategy.id)
        assert reloaded is not None
        return reloaded

    async def delete(self, strategy: Strategy) -> None:
        await self.session.delete(strategy)
        await self.session.flush()
