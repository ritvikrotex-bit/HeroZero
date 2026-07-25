"""Order execution endpoints (read-only view of what was sent to brokers)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Query

from app.api.deps import ExecutionServiceDep
from app.schemas.execution import OrderExecutionRead, TransportStatus

router = APIRouter(prefix="/executions", tags=["executions"])


@router.get("/transport", response_model=TransportStatus)
async def transport_status(service: ExecutionServiceDep) -> TransportStatus:
    """Active transport + which broker EAs are connected. Check this before
    arming: with the ``zmq`` transport both legs' brokers must appear in
    ``connected_brokers`` or execution will refuse to open a one-sided position."""
    return TransportStatus(**service.transport_status())


@router.get("", response_model=list[OrderExecutionRead])
async def list_executions(
    service: ExecutionServiceDep,
    entry_schedule_id: uuid.UUID | None = Query(default=None),
) -> list[OrderExecutionRead]:
    items = await service.list_executions(entry_schedule_id=entry_schedule_id)
    return [OrderExecutionRead.model_validate(e) for e in items]


@router.get("/{execution_id}", response_model=OrderExecutionRead)
async def get_execution(
    execution_id: uuid.UUID, service: ExecutionServiceDep
) -> OrderExecutionRead:
    return OrderExecutionRead.model_validate(await service.get_execution(execution_id))
