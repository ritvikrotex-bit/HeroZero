"""Data-access layer for symbol mappings."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.symbol_mapping import SymbolMapping


class SymbolMappingRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(
        self, *, broker_pair_id: uuid.UUID | None = None
    ) -> Sequence[SymbolMapping]:
        stmt = select(SymbolMapping).order_by(SymbolMapping.base_symbol.asc())
        if broker_pair_id is not None:
            stmt = stmt.where(SymbolMapping.broker_pair_id == broker_pair_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get(self, mapping_id: uuid.UUID) -> SymbolMapping | None:
        return await self.session.get(SymbolMapping, mapping_id)

    async def add(self, mapping: SymbolMapping) -> SymbolMapping:
        self.session.add(mapping)
        await self.session.flush()
        await self.session.refresh(mapping)
        return mapping

    async def delete(self, mapping: SymbolMapping) -> None:
        await self.session.delete(mapping)
        await self.session.flush()
