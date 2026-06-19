"""Data-access layer for order executions."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ExecutionStatus
from app.models.order_execution import OrderExecution


class OrderExecutionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(
        self, *, entry_schedule_id: uuid.UUID | None = None
    ) -> Sequence[OrderExecution]:
        stmt = select(OrderExecution).order_by(OrderExecution.created_at.asc())
        if entry_schedule_id is not None:
            stmt = stmt.where(OrderExecution.entry_schedule_id == entry_schedule_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get(self, execution_id: uuid.UUID) -> OrderExecution | None:
        return await self.session.get(OrderExecution, execution_id)

    async def list_filled_for_schedule(
        self, entry_schedule_id: uuid.UUID
    ) -> Sequence[OrderExecution]:
        stmt = select(OrderExecution).where(
            OrderExecution.entry_schedule_id == entry_schedule_id,
            OrderExecution.status == ExecutionStatus.FILLED,
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def add(self, execution: OrderExecution) -> OrderExecution:
        self.session.add(execution)
        await self.session.flush()
        return execution
