# Hero-Zero Cross Broker News Trading System — Architecture

## 1. Purpose

Place opposite trades across multiple MT5 brokers immediately before high-impact news
releases, then measure and rank brokers by execution quality. The platform must become
*smarter after every news event* by accumulating spread / slippage / latency history.

## 2. Core principle

```
Python (FastAPI)  =  the BRAIN   → all strategy, risk, scoring, analytics
MQL5 / MT5 agent  =  the HANDS   → execute orders, stream spreads/balance/time
```

No business logic lives in the EA. The EA is a thin, replaceable execution+telemetry agent.

## 3. High-level components

```
                        ┌────────────────────────┐
                        │   React + TS Dashboard  │
                        │  (Tailwind + shadcn)    │
                        └───────────┬────────────┘
                          REST + WS │
                        ┌───────────▼────────────┐
                        │     FastAPI backend     │  ◀── the brain
                        │  ┌───────────────────┐  │
                        │  │ News Engine        │  │
                        │  │ Risk / Lot Engine  │  │
                        │  │ Broker Scoring     │  │
                        │  │ Analytics Engine   │  │
                        │  │ Scheduler (APS)    │  │
                        │  └───────────────────┘  │
                        └───┬───────────────┬────┘
                            │               │
                   ┌────────▼─────┐   ┌─────▼──────────────┐
                   │ PostgreSQL   │   │ MT5ExecutionClient │  (interface)
                   │ (state +     │   │  ├─ MockMT5Client  │  ← now
                   │  analytics)  │   │  └─ RealMT5Client  │  ← later (MQL5 bridge)
                   └──────────────┘   └────────────────────┘
```

## 4. Layered backend (clean architecture)

```
api/route        HTTP concerns only (validation, status codes, deps)
   │
services/        business logic, orchestration, MT5 client usage
   │
repositories/    data access (SQLAlchemy queries) — no business rules
   │
models/          ORM entities mapped to PostgreSQL tables
```

Pydantic `schemas/` define the API contract and never expose secrets (e.g. broker password).

### MT5 execution abstraction

`services/mt5/base.py` defines `MT5ExecutionClient` — the single seam between the brain and
the broker. Today it's backed by `MockMT5Client`; later a `RealMT5Client` talks to the MQL5
EA (via a local bridge / socket / file channel) with **zero changes** to services above it.

```python
class MT5ExecutionClient(Protocol):
    async def test_connection(creds) -> ConnectionResult
    async def account_info(creds)    -> AccountInfo     # balance, equity, margin…
    async def server_time(creds)     -> datetime
    async def place_order(...)       -> OrderResult     # (future)
    async def close_order(...)       -> OrderResult      # (future)
    async def get_spread(symbol)     -> SpreadTick       # (future)
```

## 5. Data model (target)

Implemented now (Phase 1 + Phase 2 — intelligence layer):

| Table             | Purpose                                                              |
| ----------------- | ------------------------------------------------------------------- |
| `brokers`          | MT5 connections (login, server, leverage, status, **utc offset**)  |
| `news_events`      | name, impact, category, canonical symbol, UTC time, active flag    |
| `broker_pairs`     | two distinct brokers traded against each other (A ↔ B)             |
| `symbol_mappings`  | per-pair translation: `base_symbol` → broker A / broker B symbols  |
| `strategies`       | pair + mapping + direction (BUY A/SELL B…) + entry/exit offsets    |
| `entry_schedules`  | generated "prepared trades": all UTC + broker-server times, sides  |
| `order_executions` | per-leg execution result sent to a broker EA (ticket, price, status)|

Planned next (per spec):

| Table              | Purpose                                            |
| ------------------ | -------------------------------------------------- |
| `users`            | admin auth / user management                        |
| `spread_snapshots` | T-10/T-5/T-2/T-1/T0/+30s/+1m/+5m spread series       |
| `execution_stats`  | send/receive/fill timestamps, slippage, fill delay  |
| `broker_scores`    | rolling 0–100 score from spread/slippage/latency    |

### Intelligence layer (Phase 2)

The "brain that prepares trades before news" — all backend, no execution:

- **News Engine** — `NewsService` + `news_events`.
- **Time Conversion Engine** — pure `TimeConversionService`: UTC → broker-server
  wall clock, entry time (news − offset), exit time (news + offset). Heavily
  unit-tested; the highest-risk logic in the system.
- **Broker Pair Engine** — `BrokerPairService` (two distinct brokers).
- **Symbol Mapping Engine** — `SymbolMappingService`; the strategy/scheduler
  **always** use mapped per-broker symbols (never assume identical).
- **Strategy Engine** — `StrategyService`; direction → per-broker BUY/SELL sides
  via pure `resolve_sides`.
- **Entry Schedule Engine** — `EntryScheduleService.generate_all()` joins active
  news × enabled strategies and idempotently upserts fully-computed schedules.
  Driven on demand (`POST /entry-schedules/generate`) or by APScheduler — see
  [`SCHEDULER.md`](SCHEDULER.md).

## 6. Real-time layer (planned)

WebSocket channels for: broker status, live spreads, margin/equity, trade updates.
Backed by a Redis pub/sub or in-process broadcaster.

## 7. Scheduling & execution

APScheduler periodically computes, per news event and per broker server-time, the
exact entry instant (news_time − offset) and stores it as an `entry_schedule`
(generation only — [`SCHEDULER.md`](SCHEDULER.md)). The **execution layer** then
turns a prepared schedule into live orders over ZeroMQ to MQL5 EAs (BUY A / SELL B),
recording each leg in `order_executions` — [`EXECUTION.md`](EXECUTION.md).

## 8. Roadmap / phases

1. **Broker Management** — ✅ done (migration → model → repo → service → MT5 client → API → React)
2. **News + Time + Pairing + Symbol Mapping + Strategy + Entry Schedules** — ✅ done (backend)
3. **MQL5 execution agent (FastAPI → ZeroMQ → EA): open/close two legs** — ✅ done (mock + zmq transports, EA)
4. Spread collection engine + execution analytics engine
5. Risk engine + lot scaling engine
6. Broker scoring engine (0–100)
7. Dashboard, reports, monitoring
8. Deployment (out of scope here)

Deployment is intentionally out of scope.

## 9. Build status

- **Phase 1 — Broker Management**: full vertical slice incl. React UI.
- **Phase 2 — Trading Intelligence Foundation**: News, Time Conversion, Broker
  Pair, Symbol Mapping, Strategy and Entry Schedule engines — backend only.
- **Phase 3 — Execution layer**: `ExecutionService` opens/closes the two legs via
  an `ExecutionTransport` (mock default; ZeroMQ ROUTER bridge to MQL5 EAs for
  real brokers). `order_executions` table, execute/close/list endpoints, the
  MQL5 EA, and tests. No analytics / scoring / dashboards yet (by design).
