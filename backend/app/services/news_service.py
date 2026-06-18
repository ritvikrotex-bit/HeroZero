"""News event business logic."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.news_event import NewsEvent
from app.repositories.news_event_repository import NewsEventRepository
from app.schemas.news_event import NewsEventCreate, NewsEventUpdate
from app.services.exceptions import EntityNotFoundError


class NewsService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = NewsEventRepository(session)

    async def list_news(self, *, active_only: bool = False) -> Sequence[NewsEvent]:
        return await self.repo.list(active_only=active_only)

    async def get_news(self, news_id: uuid.UUID) -> NewsEvent:
        news = await self.repo.get(news_id)
        if news is None:
            raise EntityNotFoundError("NewsEvent", news_id)
        return news

    async def create_news(self, data: NewsEventCreate) -> NewsEvent:
        news = NewsEvent(
            name=data.name,
            impact=data.impact,
            category=data.category,
            symbol=data.symbol,
            utc_time=data.utc_time,
            description=data.description,
            is_active=data.is_active,
        )
        return await self.repo.add(news)

    async def update_news(self, news_id: uuid.UUID, data: NewsEventUpdate) -> NewsEvent:
        news = await self.get_news(news_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(news, field, value)
        await self.session.flush()
        await self.session.refresh(news)
        return news

    async def delete_news(self, news_id: uuid.UUID) -> None:
        news = await self.get_news(news_id)
        await self.repo.delete(news)
