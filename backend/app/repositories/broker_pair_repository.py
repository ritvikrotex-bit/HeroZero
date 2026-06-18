"""Data-access layer for broker pairs."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.broker_pair import BrokerPair


class BrokerPairRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    def _with_brokers(self, stmt):
        return stmt.options(
            selectinload(BrokerPair.broker_a),
            selectinload(BrokerPair.broker_b),
        )

    async def list(self) -> Sequence[BrokerPair]:
        stmt = self._with_brokers(
            select(BrokerPair).order_by(BrokerPair.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get(self, pair_id: uuid.UUID) -> BrokerPair | None:
        stmt = self._with_brokers(select(BrokerPair).where(BrokerPair.id == pair_id))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def add(self, pair: BrokerPair) -> BrokerPair:
        self.session.add(pair)
        await self.session.flush()
        # Reload with broker relationships populated for the response.
        reloaded = await self.get(pair.id)
        assert reloaded is not None
        return reloaded

    async def delete(self, pair: BrokerPair) -> None:
        await self.session.delete(pair)
        await self.session.flush()
