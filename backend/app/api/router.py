"""Aggregate API router (v1)."""
from fastapi import APIRouter

from app.api.routes import brokers

api_router = APIRouter()
api_router.include_router(brokers.router)
