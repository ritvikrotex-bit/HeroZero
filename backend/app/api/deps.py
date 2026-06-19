"""Shared FastAPI dependencies (service wiring, MT5 client selection)."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.services.broker_pair_service import BrokerPairService
from app.services.broker_service import BrokerService
from app.services.execution.base import ExecutionTransport
from app.services.execution.execution_service import ExecutionService
from app.services.execution.mock_transport import MockExecutionTransport
from app.services.mt5.base import MT5ExecutionClient
from app.services.mt5.mock_client import MockMT5Client
from app.services.news_service import NewsService
from app.services.scheduling.entry_schedule_service import EntryScheduleService
from app.services.strategy_service import StrategyService
from app.services.symbol_mapping_service import SymbolMappingService

SessionDep = Annotated[AsyncSession, Depends(get_db)]

# A single mock transport instance reused across requests (keeps its ticket seq).
_mock_transport = MockExecutionTransport()


def get_execution_transport() -> ExecutionTransport:
    """Select the execution transport. "zmq" requires the bridge to be running
    (started in the app lifespan); otherwise fall back to the mock."""
    if settings.execution_transport == "zmq":
        from app.services.execution.zmq_bridge import get_bridge
        from app.services.execution.zmq_transport import ZmqExecutionTransport

        bridge = get_bridge()
        if bridge is not None:
            return ZmqExecutionTransport(bridge)
    return _mock_transport


def get_mt5_client() -> MT5ExecutionClient:
    """Return the active MT5 client.

    Swap `MockMT5Client` for a `RealMT5Client` here (or via config) when the MQL5
    bridge is ready — nothing else in the codebase needs to change.
    """
    return MockMT5Client()


def get_broker_service(
    session: SessionDep,
    mt5_client: Annotated[MT5ExecutionClient, Depends(get_mt5_client)],
) -> BrokerService:
    return BrokerService(session=session, mt5_client=mt5_client)


def get_news_service(session: SessionDep) -> NewsService:
    return NewsService(session)


def get_broker_pair_service(session: SessionDep) -> BrokerPairService:
    return BrokerPairService(session)


def get_symbol_mapping_service(session: SessionDep) -> SymbolMappingService:
    return SymbolMappingService(session)


def get_strategy_service(session: SessionDep) -> StrategyService:
    return StrategyService(session)


def get_entry_schedule_service(session: SessionDep) -> EntryScheduleService:
    return EntryScheduleService(session)


def get_execution_service(
    session: SessionDep,
    transport: Annotated[ExecutionTransport, Depends(get_execution_transport)],
) -> ExecutionService:
    return ExecutionService(session, transport)


BrokerServiceDep = Annotated[BrokerService, Depends(get_broker_service)]
NewsServiceDep = Annotated[NewsService, Depends(get_news_service)]
BrokerPairServiceDep = Annotated[BrokerPairService, Depends(get_broker_pair_service)]
SymbolMappingServiceDep = Annotated[
    SymbolMappingService, Depends(get_symbol_mapping_service)
]
StrategyServiceDep = Annotated[StrategyService, Depends(get_strategy_service)]
EntryScheduleServiceDep = Annotated[
    EntryScheduleService, Depends(get_entry_schedule_service)
]
ExecutionServiceDep = Annotated[ExecutionService, Depends(get_execution_service)]
