"""Shared FastAPI dependencies (service wiring, MT5 client selection)."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.broker_service import BrokerService
from app.services.mt5.base import MT5ExecutionClient
from app.services.mt5.mock_client import MockMT5Client


def get_mt5_client() -> MT5ExecutionClient:
    """Return the active MT5 client.

    Swap `MockMT5Client` for a `RealMT5Client` here (or via config) when the MQL5
    bridge is ready — nothing else in the codebase needs to change.
    """
    return MockMT5Client()


def get_broker_service(
    session: Annotated[AsyncSession, Depends(get_db)],
    mt5_client: Annotated[MT5ExecutionClient, Depends(get_mt5_client)],
) -> BrokerService:
    return BrokerService(session=session, mt5_client=mt5_client)


BrokerServiceDep = Annotated[BrokerService, Depends(get_broker_service)]
