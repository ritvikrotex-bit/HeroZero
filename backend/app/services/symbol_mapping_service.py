"""Symbol mapping business logic."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.broker_pair import BrokerPair
from app.models.symbol_mapping import SymbolMapping
from app.repositories.symbol_mapping_repository import SymbolMappingRepository
from app.schemas.symbol_mapping import SymbolMappingCreate, SymbolMappingUpdate
from app.services.exceptions import EntityNotFoundError


class SymbolMappingService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = SymbolMappingRepository(session)

    async def list_mappings(
        self, *, broker_pair_id: uuid.UUID | None = None
    ) -> Sequence[SymbolMapping]:
        return await self.repo.list(broker_pair_id=broker_pair_id)

    async def get_mapping(self, mapping_id: uuid.UUID) -> SymbolMapping:
        mapping = await self.repo.get(mapping_id)
        if mapping is None:
            raise EntityNotFoundError("SymbolMapping", mapping_id)
        return mapping

    async def create_mapping(self, data: SymbolMappingCreate) -> SymbolMapping:
        pair = await self.session.get(BrokerPair, data.broker_pair_id)
        if pair is None:
            raise EntityNotFoundError("BrokerPair", data.broker_pair_id)
        mapping = SymbolMapping(
            broker_pair_id=data.broker_pair_id,
            base_symbol=data.base_symbol,
            broker_a_symbol=data.broker_a_symbol,
            broker_b_symbol=data.broker_b_symbol,
            is_active=data.is_active,
        )
        return await self.repo.add(mapping)

    async def update_mapping(
        self, mapping_id: uuid.UUID, data: SymbolMappingUpdate
    ) -> SymbolMapping:
        mapping = await self.get_mapping(mapping_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(mapping, field, value)
        await self.session.flush()
        await self.session.refresh(mapping)
        return mapping

    async def delete_mapping(self, mapping_id: uuid.UUID) -> None:
        mapping = await self.get_mapping(mapping_id)
        await self.repo.delete(mapping)
