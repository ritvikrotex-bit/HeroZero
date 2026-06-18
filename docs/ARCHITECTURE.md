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

Implemented now:

| Table     | Purpose                                                            |
| --------- | ----------------------------------------------------------------- |
| `brokers` | MT5 account connections (login, server, leverage, status, secret) |

Planned next (per spec):

| Table              | Purpose                                            |
| ------------------ | -------------------------------------------------- |
| `users`            | admin auth / user management                        |
| `news_events`      | name, impact, category, symbol, UTC time            |
| `symbol_mappings`  | per-broker symbol translation (XAUUSD→GOLD …)       |
| `strategies`       | broker-pair config (BUY A / SELL B, entry offset)   |
| `trades`           | per-leg execution records (prices, lots, P/L)       |
| `spread_snapshots` | T-10/T-5/T-2/T-1/T0/+30s/+1m/+5m spread series       |
| `execution_stats`  | send/receive/fill timestamps, slippage, fill delay  |
| `broker_scores`    | rolling 0–100 score from spread/slippage/latency    |

## 6. Real-time layer (planned)

WebSocket channels for: broker status, live spreads, margin/equity, trade updates.
Backed by a Redis pub/sub or in-process broadcaster.

## 7. Scheduling (planned)

APScheduler computes, per news event and per broker server-time, the exact entry instant
(news_time − offset) and fires execution commands through `MT5ExecutionClient`.

## 8. Roadmap / phases

1. **Architecture & DB design** — ✅ in progress (this doc + brokers slice)
2. Backend core engine (news, strategy, risk, symbol mapping)
3. MQL5 execution agent (`RealMT5Client` + EA)
4. Dashboard (all MVP screens)
5. Analytics engine (spread/slippage/latency reports)
6. Risk engine (margin %, exposure, drawdown, emergency close-all)
7. Broker ranking system (0–100 scoring)
8. Testing & production-readiness

Deployment is intentionally out of scope.

## 9. Current vertical slice

**Broker Management** — chosen first because every other entity (news targeting, strategy
pairing, risk calc, execution) depends on broker connections existing. It exercises every
layer: migration → model → repository → service → MT5 client → route → typed API → React UI.
