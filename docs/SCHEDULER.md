# Scheduler Design — Entry Schedule Generation

> Status: **implemented (generation only)**. The scheduler prepares trades.
> It does **not** execute them — execution is a later phase.

## Purpose

Continuously turn the intelligence-layer configuration into concrete, fully
computed **entry schedules** ("prepared trades") so that, when the execution
layer is built, it has nothing left to decide — only to fire orders at the
precomputed instants.

## Inputs → Output

```
active news_events          ┐
enabled strategies          ├──►  EntryScheduleService.generate_all()  ──►  entry_schedules
  (→ broker_pair, brokers,  │            (idempotent upsert)
   symbol_mapping)          ┘
```

A schedule is generated for every **(active news event × enabled strategy)**
pair where they match on the canonical **base symbol**, the symbol mapping is
active, and the broker pair is active.

## The matching rule (why base_symbol exists)

`news_event.symbol` is canonical (e.g. `XAUUSD`). A strategy points at a
`symbol_mapping`, which carries:

| base_symbol | broker_a_symbol | broker_b_symbol |
| ----------- | --------------- | --------------- |
| XAUUSD      | XAUUSD          | GOLD            |

Matching is on `base_symbol == news_event.symbol`. The per-broker symbols are
then **snapshotted** onto the schedule so the execution layer never assumes
symbols are identical across brokers.

## What each schedule captures

For one (news, strategy) it stores everything needed to execute, derived once:

- **UTC anchors**: `news_time_utc`, `entry_time_utc (= news − entry_offset)`,
  `exit_time_utc (= news + exit_offset, or null for MANUAL)`
- **Per broker (A and B)**: broker id, resolved symbol, **side** (BUY/SELL from
  the strategy direction), UTC offset, and the **broker-server wall-clock**
  news time and entry time
- A snapshot of the strategy decision (direction, offsets, exit method)

All timing is computed by the pure, unit-tested
[`TimeConversionService`](../backend/app/services/scheduling/time_conversion.py).

## Idempotency

Schedules are keyed by a unique `(news_event_id, strategy_id)`. Generation:

1. **creates** a schedule if none exists,
2. **updates** it if any computed field changed (e.g. the news time moved),
3. **skips** it otherwise.

Datetime comparison normalizes to the UTC instant, so a re-run never produces
spurious updates because of driver timezone representation differences.
`generate_all()` is therefore safe to run on any cadence.

## APScheduler integration

[`scheduler.py`](../backend/app/services/scheduling/scheduler.py) registers a
single `AsyncIOScheduler` interval job (`regenerate_entry_schedules`) that opens
a DB session, calls `generate_all()`, and commits.

- **Off by default.** Set `SCHEDULER_ENABLED=true` to run it; interval is
  `SCHEDULER_INTERVAL_SECONDS` (default 60s).
- Started/stopped via the FastAPI lifespan in
  [`main.py`](../backend/app/main.py).
- `coalesce=True`, `max_instances=1` so overlapping ticks can't pile up.

### On-demand generation

Independent of the background job, generation can be triggered explicitly:

```
POST /api/v1/entry-schedules/generate                 # all active news
POST /api/v1/entry-schedules/generate?news_event_id=… # one news event
```

Response: `{ created, updated, skipped, total_active_news, total_enabled_strategies }`.

## Boundaries (intentionally out of scope here)

- No order placement / MT5 calls.
- No execution-time arming or countdown — the execution layer (a future phase)
  will consume `entry_schedules` and act at `entry_time_utc`.
- Fixed UTC offsets per broker; DST-aware IANA timezones can replace them later
  without changing any caller of `TimeConversionService`.
