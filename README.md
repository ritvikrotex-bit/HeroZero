# Hero-Zero Cross Broker News Trading System

A production-grade platform that connects multiple MT5 brokers and executes opposite
("hero-zero") trades across them before high-impact news events, then measures broker
execution quality (spread expansion, slippage, latency) to rank brokers over time.

> **Design principle:** Python is the **brain**, MQL5/MT5 is the **hands**.
> All strategy, risk, scoring and analytics logic lives in the Python backend.
> Broker-side agents only execute orders and stream data back.

---

## Repository layout

```
HeroZero/
├── backend/            FastAPI service (the brain)
│   ├── app/
│   │   ├── core/       config, database engine/session
│   │   ├── models/     SQLAlchemy ORM models
│   │   ├── schemas/    Pydantic request/response models
│   │   ├── repositories/  data-access layer
│   │   ├── services/   business logic (incl. MT5 execution clients)
│   │   │   └── mt5/    MT5 client interface + mock implementation
│   │   └── api/        FastAPI routers / dependency wiring
│   ├── alembic/        database migrations
│   └── requirements.txt
├── frontend/           React + TypeScript + Tailwind + shadcn UI
│   └── src/
│       ├── features/   feature-scoped UI + data hooks (brokers, …)
│       ├── components/ shared UI primitives
│       └── lib/        API client, utilities
├── docs/
│   └── ARCHITECTURE.md
└── docker-compose.yml  local PostgreSQL for development only
```

## What's implemented so far

**Phase 1 — Broker Management** (full vertical slice, incl. UI):

- PostgreSQL `brokers` table (Alembic migration)
- FastAPI CRUD + `POST /brokers/{id}/test-connection`
- Clean-architecture layers: route → service → repository → model
- A **mock MT5 execution client** behind an interface (`MT5ExecutionClient`) so the real
  MT5/MQL5 client can be dropped in later without touching business logic
- React page: broker list, add-broker form, live status badges, "Test Connection"

**Phase 2 — Trading Intelligence Foundation** (backend only — the "brain that prepares
trades before news"; no dashboards / no execution yet):

- **News Engine**, **Broker Pair Engine**, **Symbol Mapping Engine**, **Strategy Engine**
  (`news_events`, `broker_pairs`, `symbol_mappings`, `strategies`)
- **Time Conversion Engine** — pure, unit-tested UTC ↔ broker-server-time math
- **Entry Schedule Engine** — idempotent generation of fully-computed "prepared trades"
  (`entry_schedules`), on demand via `POST /entry-schedules/generate` or via APScheduler
- Full REST API for all entities

**Phase 3 — Execution layer** (FastAPI → ZeroMQ → MQL5 EA; the "hands"):

- `ExecutionService` opens the two legs of a prepared schedule (**BUY A / SELL B**)
  and can close them; results recorded in `order_executions`
- Pluggable `ExecutionTransport`: **mock by default** (works/tests with no MT5) or a
  **ZeroMQ ROUTER bridge** to real MQL5 EAs (`EXECUTION_TRANSPORT=zmq`)
- The MQL5 EA: [`mql5/HeroZeroExecutionEA.mq5`](mql5/HeroZeroExecutionEA.mq5)
- `POST /entry-schedules/{id}/execute`, `POST /entry-schedules/{id}/close`, `GET /executions`

**45 passing unit tests** (`pytest`) cover time conversion, schedule generation,
the wire protocol, and execution (fills, partial rejection, close, idempotency).

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/SCHEDULER.md`](docs/SCHEDULER.md),
and [`docs/EXECUTION.md`](docs/EXECUTION.md).

### Running tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest                      # 28 tests, in-memory SQLite — no Postgres needed
```

---

## Running locally (development)

> No deployment. These steps are for a local dev loop only.

### 1. Database

```bash
docker compose up -d        # starts PostgreSQL on localhost:5432
```

### 2. Backend

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then edit if needed
alembic upgrade head        # create tables
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 3. Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev                 # http://localhost:5173
```

---

## Tech stack

| Layer            | Technology                                  |
| ---------------- | ------------------------------------------- |
| Frontend         | React, TypeScript, Vite, Tailwind, shadcn UI |
| Backend          | Python, FastAPI, SQLAlchemy 2 (async), Pydantic v2 |
| Database         | PostgreSQL + Alembic migrations             |
| Execution agent  | MQL5 EA (mocked for now)                     |
| Real-time        | WebSocket (planned)                          |
