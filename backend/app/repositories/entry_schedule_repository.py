"""Data-access layer for generated entry schedules."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entry_schedule import EntrySchedule
from app.models.enums import ScheduleStatus


class EntryScheduleRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(
        self,
        *,
        news_event_id: uuid.UUID | None = None,
        strategy_id: uuid.UUID | None = None,
        status: ScheduleStatus | None = None,
    ) -> Sequence[EntrySchedule]:
        stmt = select(EntrySchedule).order_by(EntrySchedule.entry_time_utc.asc())
        if news_event_id is not None:
            stmt = stmt.where(EntrySchedule.news_event_id == news_event_id)
        if strategy_id is not None:
            stmt = stmt.where(EntrySchedule.strategy_id == strategy_id)
        if status is not None:
            stmt = stmt.where(EntrySchedule.status == status)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get(self, schedule_id: uuid.UUID) -> EntrySchedule | None:
        return await self.session.get(EntrySchedule, schedule_id)

    async def get_for_news_and_strategy(
        self, news_event_id: uuid.UUID, strategy_id: uuid.UUID
    ) -> EntrySchedule | None:
        stmt = select(EntrySchedule).where(
            EntrySchedule.news_event_id == news_event_id,
            EntrySchedule.strategy_id == strategy_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def add(self, schedule: EntrySchedule) -> EntrySchedule:
        self.session.add(schedule)
        await self.session.flush()
        await self.session.refresh(schedule)
        return schedule

    async def delete(self, schedule: EntrySchedule) -> None:
        await self.session.delete(schedule)
        await self.session.flush()
