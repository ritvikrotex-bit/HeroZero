"""Broker pair business logic with referential validation."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.broker import Broker
from app.models.broker_pair import BrokerPair
from app.repositories.broker_pair_repository import BrokerPairRepository
from app.schemas.broker_pair import BrokerPairCreate, BrokerPairUpdate
from app.services.exceptions import DomainValidationError, EntityNotFoundError


class BrokerPairService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = BrokerPairRepository(session)

    async def list_pairs(self) -> Sequence[BrokerPair]:
        return await self.repo.list()

    async def get_pair(self, pair_id: uuid.UUID) -> BrokerPair:
        pair = await self.repo.get(pair_id)
        if pair is None:
            raise EntityNotFoundError("BrokerPair", pair_id)
        return pair

    async def _require_broker(self, broker_id: uuid.UUID) -> Broker:
        broker = await self.session.get(Broker, broker_id)
        if broker is None:
            raise EntityNotFoundError("Broker", broker_id)
        return broker

    async def create_pair(self, data: BrokerPairCreate) -> BrokerPair:
        if data.broker_a_id == data.broker_b_id:
            raise DomainValidationError("A broker pair needs two distinct brokers")
        await self._require_broker(data.broker_a_id)
        await self._require_broker(data.broker_b_id)
        pair = BrokerPair(
            name=data.name,
            broker_a_id=data.broker_a_id,
            broker_b_id=data.broker_b_id,
            is_active=data.is_active,
        )
        return await self.repo.add(pair)

    async def update_pair(
        self, pair_id: uuid.UUID, data: BrokerPairUpdate
    ) -> BrokerPair:
        pair = await self.get_pair(pair_id)
        new_a = data.broker_a_id if data.broker_a_id is not None else pair.broker_a_id
        new_b = data.broker_b_id if data.broker_b_id is not None else pair.broker_b_id
        if new_a == new_b:
            raise DomainValidationError("A broker pair needs two distinct brokers")
        if data.broker_a_id is not None:
            await self._require_broker(data.broker_a_id)
        if data.broker_b_id is not None:
            await self._require_broker(data.broker_b_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(pair, field, value)
        await self.session.flush()
        return await self.get_pair(pair.id)

    async def delete_pair(self, pair_id: uuid.UUID) -> None:
        pair = await self.get_pair(pair_id)
        await self.repo.delete(pair)
