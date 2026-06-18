"""APScheduler integration.

A single recurring job periodically regenerates entry schedules from active news
+ enabled strategies. It is OFF by default (settings.scheduler_enabled) and can
always be triggered on demand via POST /entry-schedules/generate.

The job ONLY prepares schedules. Trade execution is a later phase.
"""
from __future__ import annotations

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.services.scheduling.entry_schedule_service import EntryScheduleService

logger = logging.getLogger("herozero.scheduler")

_scheduler: AsyncIOScheduler | None = None
GENERATE_JOB_ID = "regenerate_entry_schedules"


async def regenerate_entry_schedules() -> None:
    """Scheduler job body: open a session, regenerate, commit."""
    async with AsyncSessionLocal() as session:
        service = EntryScheduleService(session)
        summary = await service.generate_all()
        await session.commit()
    logger.info(
        "entry schedules regenerated: created=%d updated=%d skipped=%d "
        "(news=%d strategies=%d)",
        summary.created,
        summary.updated,
        summary.skipped,
        summary.total_active_news,
        summary.total_enabled_strategies,
    )


def start_scheduler() -> AsyncIOScheduler | None:
    """Start the background scheduler if enabled. Idempotent."""
    global _scheduler
    if not settings.scheduler_enabled:
        logger.info("scheduler disabled (SCHEDULER_ENABLED=false); not starting")
        return None
    if _scheduler is not None:
        return _scheduler

    _scheduler = AsyncIOScheduler(timezone="UTC")
    _scheduler.add_job(
        regenerate_entry_schedules,
        trigger=IntervalTrigger(seconds=settings.scheduler_interval_seconds),
        id=GENERATE_JOB_ID,
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )
    _scheduler.start()
    logger.info(
        "scheduler started: regenerating every %ds", settings.scheduler_interval_seconds
    )
    return _scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
