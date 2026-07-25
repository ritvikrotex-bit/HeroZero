"""Async ZeroMQ ROUTER bridge between the backend and MQL5 EAs.

Each EA connects with a DEALER socket whose identity is its broker_id, and sends
a REGISTER frame. The bridge can then address commands to a specific broker and
await the matching REPLY (correlated by request_id).

`pyzmq` is imported lazily so the app runs without it when EXECUTION_TRANSPORT=mock.
"""
from __future__ import annotations

import asyncio
import logging
import time

from app.services.execution.base import OrderResult, TransportError
from app.services.execution.protocol import (
    PingMessage,
    RegisterMessage,
    ReplyMessage,
    parse_inbound,
)

logger = logging.getLogger("herozero.zmq")


class ZmqBridge:
    # An EA is considered "connected" if a REGISTER/PING/REPLY was seen within
    # this window. EAs heartbeat every ~10s (HeartbeatSec), so 30s tolerates a
    # couple of missed beats before we treat the EA as gone.
    LIVENESS_WINDOW_S = 30.0

    def __init__(self, bind_address: str, request_timeout_ms: int):
        self._bind_address = bind_address
        self._request_timeout = request_timeout_ms / 1000
        self._ctx = None
        self._socket = None
        self._recv_task: asyncio.Task | None = None
        # broker_id -> raw DEALER identity frame
        self._identities: dict[str, bytes] = {}
        self._last_seen: dict[str, float] = {}
        # request_id -> Future[OrderResult]
        self._pending: dict[str, asyncio.Future] = {}
        self._lock = asyncio.Lock()

    # ---- lifecycle ---------------------------------------------------------
    async def start(self) -> None:
        import zmq
        import zmq.asyncio

        self._ctx = zmq.asyncio.Context.instance()
        self._socket = self._ctx.socket(zmq.ROUTER)
        self._socket.bind(self._bind_address)
        self._recv_task = asyncio.create_task(self._recv_loop())
        logger.info("ZMQ bridge listening on %s", self._bind_address)

    async def stop(self) -> None:
        if self._recv_task:
            self._recv_task.cancel()
            try:
                await self._recv_task
            except asyncio.CancelledError:
                pass
        if self._socket is not None:
            self._socket.close(0)
        logger.info("ZMQ bridge stopped")

    # ---- inbound -----------------------------------------------------------
    async def _recv_loop(self) -> None:
        assert self._socket is not None
        while True:
            try:
                frames = await self._socket.recv_multipart()
            except asyncio.CancelledError:
                raise
            except Exception:  # pragma: no cover - transport noise
                logger.exception("ZMQ recv error")
                continue
            if not frames:  # pragma: no cover - defensive
                continue
            # A raw DEALER → ROUTER message is [identity, payload]; a REQ-style
            # peer would insert an empty delimiter ([identity, b"", payload]).
            # Take first as identity and last as payload so either framing works
            # instead of being silently dropped on an unpack error.
            identity, payload = frames[0], frames[-1]
            try:
                self._handle(identity, payload.decode("utf-8", errors="replace"))
            except Exception:  # pragma: no cover
                logger.exception("ZMQ message handling error")

    def _handle(self, identity: bytes, text: str) -> None:
        message = parse_inbound(text)
        if isinstance(message, RegisterMessage):
            self._identities[message.broker_id] = identity
            self._last_seen[message.broker_id] = time.time()
            logger.info(
                "EA registered: broker=%s login=%s server=%s",
                message.broker_id, message.login, message.server,
            )
        elif isinstance(message, PingMessage):
            self._last_seen[message.broker_id] = time.time()
        elif isinstance(message, ReplyMessage):
            future = self._pending.pop(message.request_id, None)
            if future and not future.done():
                future.set_result(message.result)

    # ---- outbound ----------------------------------------------------------
    async def request(self, broker_id: str, request_id: str, payload: str) -> OrderResult:
        if self._socket is None:
            raise TransportError("ZMQ bridge not started")
        identity = self._identities.get(broker_id)
        if identity is None:
            raise TransportError(f"no EA registered for broker {broker_id}")

        loop = asyncio.get_running_loop()
        future: asyncio.Future = loop.create_future()
        self._pending[request_id] = future
        async with self._lock:
            await self._socket.send_multipart([identity, payload.encode("utf-8")])
        try:
            return await asyncio.wait_for(future, timeout=self._request_timeout)
        except asyncio.TimeoutError as exc:
            self._pending.pop(request_id, None)
            raise TransportError(
                f"timeout waiting for EA reply (broker {broker_id})"
            ) from exc

    def registered_brokers(self) -> list[str]:
        return list(self._identities.keys())

    def connected_broker_ids(self) -> set[str]:
        """Brokers whose EA has registered and been heard from recently."""
        now = time.time()
        return {
            broker_id
            for broker_id, last in self._last_seen.items()
            if broker_id in self._identities
            and now - last <= self.LIVENESS_WINDOW_S
        }


# Module-level singleton, started/stopped by the FastAPI lifespan.
_bridge: ZmqBridge | None = None


def init_bridge(bind_address: str, request_timeout_ms: int) -> ZmqBridge:
    global _bridge
    _bridge = ZmqBridge(bind_address, request_timeout_ms)
    return _bridge


def get_bridge() -> ZmqBridge | None:
    return _bridge
