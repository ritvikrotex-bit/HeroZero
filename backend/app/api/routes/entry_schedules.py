"""Entry schedule endpoints (read + on-demand generation; never executes)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status

from app.api.deps import EntryScheduleServiceDep, ExecutionServiceDep
from app.core.config import settings
from app.models.enums import ScheduleStatus
from app.schemas.entry_schedule import EntryScheduleRead, GenerateSchedulesResult
from app.schemas.execution import (
    ExecuteRequest,
    ExecutionResult,
    OrderExecutionRead,
)

router = APIRouter(prefix="/entry-schedules", tags=["entry-schedules"])


@router.get("", response_model=list[EntryScheduleRead])
async def list_entry_schedules(
    service: EntryScheduleServiceDep,
    news_event_id: uuid.UUID | None = Query(default=None),
    strategy_id: uuid.UUID | None = Query(default=None),
    status_filter: ScheduleStatus | None = Query(default=None, alias="status"),
) -> list[EntryScheduleRead]:
    items = await service.list_schedules(
        news_event_id=news_event_id,
        strategy_id=strategy_id,
        status=status_filter,
    )
    return [EntryScheduleRead.model_validate(s) for s in items]


@router.post("/generate", response_model=GenerateSchedulesResult)
async def generate_entry_schedules(
    service: EntryScheduleServiceDep,
    news_event_id: uuid.UUID | None = Query(
        default=None, description="Limit generation to one news event"
    ),
) -> GenerateSchedulesResult:
    """Generate/refresh entry schedules from active news + enabled strategies.

    Idempotent: safe to call repeatedly. Prepares schedules only — no execution.
    """
    if news_event_id is not None:
        summary = await service.generate_for_news_event(news_event_id)
    else:
        summary = await service.generate_all()
    return GenerateSchedulesResult(
        created=summary.created,
        updated=summary.updated,
        skipped=summary.skipped,
        total_active_news=summary.total_active_news,
        total_enabled_strategies=summary.total_enabled_strategies,
    )


def _to_result(schedule, legs) -> ExecutionResult:
    return ExecutionResult(
        entry_schedule_id=schedule.id,
        schedule_status=schedule.status,
        legs=[OrderExecutionRead.model_validate(leg) for leg in legs],
    )


@router.post("/{schedule_id}/execute", response_model=ExecutionResult)
async def execute_entry_schedule(
    schedule_id: uuid.UUID,
    service: ExecutionServiceDep,
    payload: ExecuteRequest | None = None,
) -> ExecutionResult:
    """Execute both legs of a prepared schedule (BUY A / SELL B). Idempotent:
    refuses to re-execute a schedule that already has filled orders."""
    req = payload or ExecuteRequest(volume=settings.default_order_volume)
    schedule, legs = await service.execute_schedule(
        schedule_id, volume=req.volume, deviation_points=req.deviation_points
    )
    return _to_result(schedule, legs)


@router.post("/{schedule_id}/close", response_model=ExecutionResult)
async def close_entry_schedule(
    schedule_id: uuid.UUID, service: ExecutionServiceDep
) -> ExecutionResult:
    """Close all filled positions previously opened for this schedule."""
    schedule, legs = await service.close_schedule(schedule_id)
    return _to_result(schedule, legs)


@router.get("/{schedule_id}", response_model=EntryScheduleRead)
async def get_entry_schedule(
    schedule_id: uuid.UUID, service: EntryScheduleServiceDep
) -> EntryScheduleRead:
    return EntryScheduleRead.model_validate(await service.get_schedule(schedule_id))


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_entry_schedule(
    schedule_id: uuid.UUID, service: EntryScheduleServiceDep
) -> None:
    await service.delete_schedule(schedule_id)
