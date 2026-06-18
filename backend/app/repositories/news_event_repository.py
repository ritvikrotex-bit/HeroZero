"""Data-access layer for news events."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.news_event import NewsEvent


class NewsEventRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(self, *, active_only: bool = False) -> Sequence[NewsEvent]:
        stmt = select(NewsEvent).order_by(NewsEvent.utc_time.asc())
        if active_only:
            stmt = stmt.where(NewsEvent.is_active.is_(True))
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get(self, news_event_id: uuid.UUID) -> NewsEvent | None:
        return await self.session.get(NewsEvent, news_event_id)

    async def add(self, news_event: NewsEvent) -> NewsEvent:
        self.session.add(news_event)
        await self.session.flush()
        await self.session.refresh(news_event)
        return news_event

    async def delete(self, news_event: NewsEvent) -> None:
        await self.session.delete(news_event)
        await self.session.flush()
