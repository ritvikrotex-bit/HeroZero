# Execution Layer (Phase 3) — FastAPI → ZeroMQ → MQL5 EA

> Goal: place a **BUY on Broker A** and a **SELL on Broker B** before news,
> from a prepared `entry_schedule`. Python decides; the EA only executes.

```
EntrySchedule (prepared)              ┌────────────── MT5 terminal A ───────┐
   │                                  │  HeroZeroExecutionEA (DEALER)        │
POST /entry-schedules/{id}/execute    │   id = broker_a_id                   │
   │                                  └───────────────▲──────────────────────┘
ExecutionService                                      │ OPEN/CLOSE  ▼ REPLY
   │ open_order(broker_a, …)            ┌──────────────┴───────────────┐
   ├──────────────────────────────────►│  ZeroMQ ROUTER (backend)      │
   │ open_order(broker_b, …)            │  ZmqBridge — routes by id     │
   │                                    └──────────────▲───────────────┘
   ▼                                                   │ OPEN/CLOSE ▼ REPLY
order_executions (one row per leg)     ┌───────────────┴──────────────────────┐
   + schedule.status = EXECUTED/FAILED │  HeroZeroExecutionEA (DEALER)         │
                                        │   id = broker_b_id   (MT5 terminal B) │
                                        └───────────────────────────────────────┘
```

## Transports

`ExecutionService` depends on an `ExecutionTransport` (interface in
[`base.py`](../backend/app/services/execution/base.py)):

| Transport | When | Behaviour |
| --------- | ---- | --------- |
| `MockExecutionTransport` | `EXECUTION_TRANSPORT=mock` (default) | simulates fills — MVP works & tests run with **no MT5** |
| `ZmqExecutionTransport`  | `EXECUTION_TRANSPORT=zmq` | sends commands to real EAs via the ROUTER bridge |

Switching is config-only; `ExecutionService` is unchanged.

## Wire protocol (pipe-delimited UTF-8)

Chosen over JSON so the EA parses with `StringSplit(msg, '|')` — no MQL5 JSON lib.

```
backend → EA :  OPEN|<rid>|<symbol>|<side>|<volume>|<deviation>|<comment>
                CLOSE|<rid>|<ticket>
EA → backend :  REGISTER|<broker_id>|<login>|<server>
                PING|<broker_id>
                REPLY|<rid>|<status>|<ticket>|<price>|<error>
                  status ∈ {filled, rejected, error, closed}
```

`<rid>` (request id) correlates a command with its reply. Codec + tests:
[`protocol.py`](../backend/app/services/execution/protocol.py),
[`test_execution_protocol.py`](../backend/tests/test_execution_protocol.py).

## ZeroMQ topology

- Backend binds one **ROUTER** socket (`ZMQ_BIND_ADDRESS`, default `tcp://*:5555`).
- Each EA connects a **DEALER** whose `ZMQ_IDENTITY = broker_id`, then sends
  `REGISTER`. The bridge maps `broker_id → socket identity` and can address each
  broker independently — this is what makes it multi-broker.
- `ZmqBridge.request()` sends a command and awaits the matching `REPLY` (by rid)
  with a timeout (`ZMQ_REQUEST_TIMEOUT_MS`). Started/stopped in the FastAPI
  lifespan only when `EXECUTION_TRANSPORT=zmq`.

## API

| Endpoint | Purpose |
| -------- | ------- |
| `GET  /api/v1/executions/transport` | **check before arming** — active transport + which broker EAs are connected |
| `POST /api/v1/entry-schedules/{id}/execute` | execute both legs; body `{ volume, deviation_points }` (volume defaults to `DEFAULT_ORDER_VOLUME`) |
| `POST /api/v1/entry-schedules/{id}/close`   | close all filled positions for the schedule |
| `GET  /api/v1/executions?entry_schedule_id=` | view order legs + status |
| `GET  /api/v1/executions/{id}`              | one execution leg |

Execution safety semantics:

- **Idempotent-guarded** — a schedule that already has filled orders (or status
  `EXECUTED`) refuses re-execution.
- **Preflight connectivity** — with the `zmq` transport, execution opens *nothing*
  unless **both** legs' broker EAs are currently connected (heartbeat seen within
  30s). This kills the most common cause of a one-sided position: firing while one
  EA isn't attached. (The mock can't report connectivity, so it skips this.)
- **Auto-unwind** — if one leg fills but the other fails (rejected / timeout /
  drop), the filled leg is **immediately closed** so both books end flat, and the
  schedule becomes `FAILED`. The filled-then-closed leg shows `status=closed` with
  note `auto-unwound: opposite leg failed`. If the unwind close *itself* fails the
  position is still open: the leg stays `filled` with `error_message` prefixed
  `AUTO-UNWIND FAILED (position still OPEN)` — **watch for this**.
- On full success the schedule rolls up to `EXECUTED`.

Lot size is a fixed `volume` for the MVP — **risk/lot-scaling is a later phase**.

## The MQL5 EA

[`mql5/HeroZeroExecutionEA.mq5`](../mql5/HeroZeroExecutionEA.mq5).

Setup:
1. Install [mql-zmq](https://github.com/dingmaotu/mql-zmq): copy `Include/Zmq` →
   `MQL5/Include/Zmq` and `libzmq.dll` → `MQL5/Libraries`.
2. Compile the EA in MetaEditor.
3. Attach it in each broker's terminal with inputs:
   - `BackendEndpoint` = `tcp://<backend-host>:5555`
   - `BrokerId` = the broker's UUID from `GET /api/v1/brokers`
   - allow DLL imports + algo trading.

On each timer tick the EA heartbeats (`PING`), drains pending `OPEN`/`CLOSE`
commands, executes them with `CTrade`, and replies. Filling mode is selected
**per traded symbol** (`SetTypeFillingBySymbol(symbol)`) so a broker that requires
FOK/IOC doesn't reject the order. (Ticket reported is the position ticket on
hedging accounts; netting close-by-symbol can be added later.)

## Going live (mock → real account)

Do this on **demo accounts first** — the BUY-A/SELL-B logic is identical, only the
money is fake.

1. **Backend**: set in `.env`:
   ```
   EXECUTION_TRANSPORT=zmq
   ZMQ_BIND_ADDRESS=tcp://*:5555        # bind all interfaces if EAs are remote
   ZMQ_REQUEST_TIMEOUT_MS=5000
   ```
   `pip install -r requirements.txt` already includes `pyzmq`. Start the backend;
   the ROUTER bridge starts with it.
2. **Each MT5 terminal** (one per broker): install `mql-zmq`, compile the EA, attach
   it to any chart with `BrokerId` = that broker's UUID from `GET /api/v1/brokers`
   and `BackendEndpoint` = `tcp://<backend-host>:5555`. Enable **Allow DLL imports**
   and **Allow Algo Trading**.
3. **Confirm both EAs are live** before arming:
   ```
   GET /api/v1/executions/transport
   → { "transport": "zmq", "connected_brokers": ["<broker_a_id>", "<broker_b_id>"] }
   ```
   Both ids must be present. If one is missing, `execute` will refuse (preflight).
4. **Fire one schedule** with a minimum lot well before a news event and watch
   `GET /api/v1/executions?entry_schedule_id=…`: expect one `filled` BUY on A and
   one `filled` SELL on B, schedule `EXECUTED`. Then `POST …/close` and confirm both
   `closed`. Verify the tickets/positions in each terminal.

### Known limitation — verify after a timeout

A request **timeout is ambiguous**: the order may have actually executed at the
broker even though no `REPLY` came back. The backend marks that leg `error` and
auto-unwind can't act (it has no ticket), so a position could be open that the
backend doesn't know about. After any `error`/timeout leg, **check the terminal**.
Automated reconciliation (query open positions by magic number / comment) is a
deliberate later phase.

## Out of scope here (by design)

Analytics, P/L, slippage/latency capture, broker scoring, auto-arming at
`entry_time_utc`, and lot scaling — all later phases. This layer just makes the
two-leg trade fire and reports status.
