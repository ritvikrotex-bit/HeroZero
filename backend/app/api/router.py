"""Aggregate API router (v1)."""
from fastapi import APIRouter

from app.api.routes import (
    broker_pairs,
    brokers,
    entry_schedules,
    executions,
    news_events,
    strategies,
    symbol_mappings,
)

api_router = APIRouter()
api_router.include_router(brokers.router)
api_router.include_router(news_events.router)
api_router.include_router(broker_pairs.router)
api_router.include_router(symbol_mappings.router)
api_router.include_router(strategies.router)
api_router.include_router(entry_schedules.router)
api_router.include_router(executions.router)
