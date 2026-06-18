"""TimeConversionService — the critical, pure timing core of Hero-Zero.

Given a news event time (UTC), a strategy's entry/exit configuration and two
brokers' UTC offsets, it computes:

  * entry_time_utc  = news_time_utc - entry_offset
  * exit_time_utc   = news_time_utc + exit_offset   (TIME_BASED) or None (MANUAL)
  * per broker      : the broker-server (wall-clock) news time and entry time

No database, no I/O — fully deterministic and unit-tested. Offsets are fixed
minutes-from-UTC (e.g. GMT+2 -> 120); DST-aware IANA zones can be layered on
later without changing callers.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.models.enums import ExitMethod


def _as_utc(dt: datetime) -> datetime:
    """Coerce to a timezone-aware UTC datetime (assume naive inputs are UTC)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@dataclass(frozen=True)
class BrokerTimes:
    """Broker-server wall-clock times (naive local) for one leg."""

    utc_offset_minutes: int
    server_news_time: datetime
    server_entry_time: datetime


@dataclass(frozen=True)
class PairSchedule:
    """Full computed timing plan for a news event + strategy on a broker pair."""

    news_time_utc: datetime
    entry_time_utc: datetime
    exit_time_utc: datetime | None
    broker_a: BrokerTimes
    broker_b: BrokerTimes


class TimeConversionService:
    """Stateless timing calculations. All methods are pure."""

    @staticmethod
    def to_broker_wall_clock(utc_dt: datetime, offset_minutes: int) -> datetime:
        """Convert a UTC instant to the broker's server wall clock (naive local).

        e.g. 12:30 UTC with offset +120 -> 14:30 (naive, broker-local).
        """
        shifted = _as_utc(utc_dt) + timedelta(minutes=offset_minutes)
        return shifted.replace(tzinfo=None)

    @staticmethod
    def compute_entry_time(news_time_utc: datetime, entry_offset_seconds: int) -> datetime:
        """Entry instant in UTC = news time minus the 'enter before' offset."""
        return _as_utc(news_time_utc) - timedelta(seconds=entry_offset_seconds)

    @staticmethod
    def compute_exit_time(
        news_time_utc: datetime,
        exit_method: ExitMethod,
        exit_offset_seconds: int | None,
    ) -> datetime | None:
        """Exit instant in UTC for TIME_BASED exits; None for MANUAL."""
        if exit_method == ExitMethod.TIME_BASED:
            if exit_offset_seconds is None:
                raise ValueError("exit_offset_seconds required for TIME_BASED exit")
            return _as_utc(news_time_utc) + timedelta(seconds=exit_offset_seconds)
        return None

    @classmethod
    def _broker_times(
        cls,
        news_time_utc: datetime,
        entry_time_utc: datetime,
        offset_minutes: int,
    ) -> BrokerTimes:
        return BrokerTimes(
            utc_offset_minutes=offset_minutes,
            server_news_time=cls.to_broker_wall_clock(news_time_utc, offset_minutes),
            server_entry_time=cls.to_broker_wall_clock(entry_time_utc, offset_minutes),
        )

    @classmethod
    def compute_pair_schedule(
        cls,
        *,
        news_time_utc: datetime,
        entry_offset_seconds: int,
        exit_method: ExitMethod,
        exit_offset_seconds: int | None,
        broker_a_offset_minutes: int,
        broker_b_offset_minutes: int,
    ) -> PairSchedule:
        """Compute the complete timing plan for both legs of a broker pair."""
        news_utc = _as_utc(news_time_utc)
        entry_utc = cls.compute_entry_time(news_utc, entry_offset_seconds)
        exit_utc = cls.compute_exit_time(news_utc, exit_method, exit_offset_seconds)
        return PairSchedule(
            news_time_utc=news_utc,
            entry_time_utc=entry_utc,
            exit_time_utc=exit_utc,
            broker_a=cls._broker_times(news_utc, entry_utc, broker_a_offset_minutes),
            broker_b=cls._broker_times(news_utc, entry_utc, broker_b_offset_minutes),
        )
