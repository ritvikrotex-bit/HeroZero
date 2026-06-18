"""EntryScheduleService — turns active news + enabled strategies into fully
computed, idempotent entry schedules ('prepared trades').

Generation is the join of two sets:
    active news events  ×  enabled strategies (matched by canonical base symbol)

For each match it computes all timing via TimeConversionService, resolves the
per-broker sides via strategy_logic, and upserts one EntrySchedule keyed by
(news_event_id, strategy_id) — so running it repeatedly never duplicates and
always reflects the latest news time / strategy config.

It does NOT execute anything.
"""
from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entry_schedule import EntrySchedule
from app.models.news_event import NewsEvent
from app.models.strategy import Strategy
from app.repositories.entry_schedule_repository import EntryScheduleRepository
from app.repositories.news_event_repository import NewsEventRepository
from app.repositories.strategy_repository import StrategyRepository
from app.services.exceptions import EntityNotFoundError
from app.services.scheduling.strategy_logic import resolve_sides
from app.services.scheduling.time_conversion import TimeConversionService


@dataclass
class GenerationSummary:
    created: int = 0
    updated: int = 0
    skipped: int = 0
    total_active_news: int = 0
    total_enabled_strategies: int = 0


class EntryScheduleService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.schedules = EntryScheduleRepository(session)
        self.news = NewsEventRepository(session)
        self.strategies = StrategyRepository(session)

    # ---- read --------------------------------------------------------------
    async def list_schedules(self, **filters) -> Sequence[EntrySchedule]:
        return await self.schedules.list(**filters)

    async def get_schedule(self, schedule_id: uuid.UUID) -> EntrySchedule:
        schedule = await self.schedules.get(schedule_id)
        if schedule is None:
            raise EntityNotFoundError("EntrySchedule", schedule_id)
        return schedule

    async def delete_schedule(self, schedule_id: uuid.UUID) -> None:
        schedule = await self.get_schedule(schedule_id)
        await self.schedules.delete(schedule)

    # ---- generation --------------------------------------------------------
    async def generate_all(self) -> GenerationSummary:
        """Generate/refresh schedules for every active news event."""
        summary = GenerationSummary()
        active_news = await self.news.list(active_only=True)
        summary.total_active_news = len(active_news)
        seen_strategy_ids: set[uuid.UUID] = set()
        for news in active_news:
            await self._generate_for_news(news, summary, seen_strategy_ids)
        summary.total_enabled_strategies = len(seen_strategy_ids)
        return summary

    async def generate_for_news_event(self, news_id: uuid.UUID) -> GenerationSummary:
        """Generate/refresh schedules for a single news event."""
        news = await self.news.get(news_id)
        if news is None:
            raise EntityNotFoundError("NewsEvent", news_id)
        summary = GenerationSummary(total_active_news=1)
        seen: set[uuid.UUID] = set()
        await self._generate_for_news(news, summary, seen)
        summary.total_enabled_strategies = len(seen)
        return summary

    async def _generate_for_news(
        self,
        news: NewsEvent,
        summary: GenerationSummary,
        seen_strategy_ids: set[uuid.UUID],
    ) -> None:
        if not news.is_active:
            return
        matched = await self.strategies.list_enabled_for_symbol(news.symbol)
        for strategy in matched:
            seen_strategy_ids.add(strategy.id)
            existing = await self.schedules.get_for_news_and_strategy(
                news.id, strategy.id
            )
            computed = self._compute_fields(news, strategy)
            if existing is None:
                self.session.add(EntrySchedule(**computed))
                await self.session.flush()
                summary.created += 1
            elif self._differs(existing, computed):
                for field, value in computed.items():
                    setattr(existing, field, value)
                await self.session.flush()
                summary.updated += 1
            else:
                summary.skipped += 1

    def _compute_fields(self, news: NewsEvent, strategy: Strategy) -> dict:
        pair = strategy.broker_pair
        mapping = strategy.symbol_mapping
        a_offset = pair.broker_a.server_utc_offset_minutes
        b_offset = pair.broker_b.server_utc_offset_minutes

        plan = TimeConversionService.compute_pair_schedule(
            news_time_utc=news.utc_time,
            entry_offset_seconds=strategy.entry_offset_seconds,
            exit_method=strategy.exit_method,
            exit_offset_seconds=strategy.exit_offset_seconds,
            broker_a_offset_minutes=a_offset,
            broker_b_offset_minutes=b_offset,
        )
        side_a, side_b = resolve_sides(strategy.direction)

        return {
            "news_event_id": news.id,
            "strategy_id": strategy.id,
            "broker_pair_id": pair.id,
            "direction": strategy.direction,
            "base_symbol": mapping.base_symbol,
            "entry_offset_seconds": strategy.entry_offset_seconds,
            "exit_method": strategy.exit_method,
            "exit_offset_seconds": strategy.exit_offset_seconds,
            # broker A leg
            "broker_a_id": pair.broker_a_id,
            "broker_a_symbol": mapping.broker_a_symbol,
            "broker_a_side": side_a,
            "broker_a_utc_offset_minutes": plan.broker_a.utc_offset_minutes,
            "broker_a_server_news_time": plan.broker_a.server_news_time,
            "broker_a_server_entry_time": plan.broker_a.server_entry_time,
            # broker B leg
            "broker_b_id": pair.broker_b_id,
            "broker_b_symbol": mapping.broker_b_symbol,
            "broker_b_side": side_b,
            "broker_b_utc_offset_minutes": plan.broker_b.utc_offset_minutes,
            "broker_b_server_news_time": plan.broker_b.server_news_time,
            "broker_b_server_entry_time": plan.broker_b.server_entry_time,
            # UTC reference
            "news_time_utc": plan.news_time_utc,
            "entry_time_utc": plan.entry_time_utc,
            "exit_time_utc": plan.exit_time_utc,
        }

    @staticmethod
    def _norm(value):
        """Compare datetimes by UTC instant so differing tzinfo representations
        (e.g. SQLite naive vs psycopg tz-aware) don't trigger spurious updates."""
        if isinstance(value, datetime) and value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    @classmethod
    def _differs(cls, existing: EntrySchedule, computed: dict) -> bool:
        """Whether a regeneration would change any computed field."""
        for field, value in computed.items():
            if cls._norm(getattr(existing, field)) != cls._norm(value):
                return True
        return False
