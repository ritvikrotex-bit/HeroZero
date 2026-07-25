"""ExecutionTransport backed by the ZeroMQ bridge (talks to real MQL5 EAs)."""
from __future__ import annotations

import uuid

from app.services.execution.base import (
    ExecutionTransport,
    OpenOrderCommand,
    OrderResult,
    TransportError,
)
from app.services.execution.protocol import encode_close, encode_open
from app.services.execution.zmq_bridge import ZmqBridge


class ZmqExecutionTransport(ExecutionTransport):
    def __init__(self, bridge: ZmqBridge):
        self._bridge = bridge

    def name(self) -> str:
        return "zmq"

    def connected_broker_ids(self) -> set[str] | None:
        return self._bridge.connected_broker_ids()

    async def open_order(
        self, broker_id: uuid.UUID, command: OpenOrderCommand, *, request_id: str
    ) -> OrderResult:
        payload = encode_open(request_id, command)
        return await self._bridge.request(str(broker_id), request_id, payload)

    async def close_order(
        self, broker_id: uuid.UUID, ticket: int, *, request_id: str
    ) -> OrderResult:
        payload = encode_close(request_id, ticket)
        return await self._bridge.request(str(broker_id), request_id, payload)


__all__ = ["ZmqExecutionTransport", "TransportError"]
