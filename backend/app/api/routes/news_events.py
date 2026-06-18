"""News event endpoints."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status

from app.api.deps import NewsServiceDep
from app.schemas.news_event import NewsEventCreate, NewsEventRead, NewsEventUpdate

router = APIRouter(prefix="/news-events", tags=["news-events"])


@router.get("", response_model=list[NewsEventRead])
async def list_news_events(
    service: NewsServiceDep,
    active_only: bool = Query(default=False),
) -> list[NewsEventRead]:
    items = await service.list_news(active_only=active_only)
    return [NewsEventRead.model_validate(n) for n in items]


@router.post("", response_model=NewsEventRead, status_code=status.HTTP_201_CREATED)
async def create_news_event(
    payload: NewsEventCreate, service: NewsServiceDep
) -> NewsEventRead:
    news = await service.create_news(payload)
    return NewsEventRead.model_validate(news)


@router.get("/{news_id}", response_model=NewsEventRead)
async def get_news_event(news_id: uuid.UUID, service: NewsServiceDep) -> NewsEventRead:
    return NewsEventRead.model_validate(await service.get_news(news_id))


@router.patch("/{news_id}", response_model=NewsEventRead)
async def update_news_event(
    news_id: uuid.UUID, payload: NewsEventUpdate, service: NewsServiceDep
) -> NewsEventRead:
    return NewsEventRead.model_validate(await service.update_news(news_id, payload))


@router.delete("/{news_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_news_event(news_id: uuid.UUID, service: NewsServiceDep) -> None:
    await service.delete_news(news_id)
