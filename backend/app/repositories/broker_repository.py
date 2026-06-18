"""Data-access layer for brokers. No business rules live here."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.broker import Broker, BrokerStatus


class BrokerRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(self) -> Sequence[Broker]:
        result = await self.session.execute(
            select(Broker).order_by(Broker.created_at.desc())
        )
        return result.scalars().all()

    async def get(self, broker_id: uuid.UUID) -> Broker | None:
        return await self.session.get(Broker, broker_id)

    async def add(self, broker: Broker) -> Broker:
        self.session.add(broker)
        await self.session.flush()
        await self.session.refresh(broker)
        return broker

    async def delete(self, broker: Broker) -> None:
        await self.session.delete(broker)
        await self.session.flush()

    async def set_status(self, broker: Broker, status: BrokerStatus) -> Broker:
        broker.status = status
        await self.session.flush()
        await self.session.refresh(broker)
        return broker
