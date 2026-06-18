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

This repo currently contains the **first vertical slice: Broker Management**, proving the
full stack end-to-end:

- PostgreSQL `brokers` table (Alembic migration)
- FastAPI CRUD + `POST /brokers/{id}/test-connection`
- Clean-architecture layers: route → service → repository → model
- A **mock MT5 execution client** behind an interface (`MT5ExecutionClient`) so the real
  MT5/MQL5 client can be dropped in later without touching business logic
- React page: broker list, add-broker form, live status badges, "Test Connection"

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full target design and roadmap.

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
