"""Execution transport contract: the seam between the Python brain and the MT5
'hands'. Today backed by a mock; the ZeroMQ transport talks to real MQL5 EAs.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from app.models.enums import OrderSide


@dataclass(frozen=True)
class OpenOrderCommand:
    symbol: str
    side: OrderSide
    volume: float
    deviation_points: int = 20
    comment: str = ""


@dataclass(frozen=True)
class OrderResult:
    """Reply from a broker EA for an open or close command."""

    ok: bool
    ticket: int | None = None
    price: float | None = None
    error: str | None = None


class TransportError(Exception):
    """Raised when a command cannot be delivered or no reply arrives in time."""


@runtime_checkable
class ExecutionTransport(Protocol):
    def name(self) -> str:
        """Short transport identifier, e.g. ``"mock"`` or ``"zmq"``."""
        ...

    def connected_broker_ids(self) -> set[str] | None:
        """Broker ids (as strings) with a live EA connection right now.

        Returns ``None`` when the transport cannot report connectivity (e.g. the
        mock), meaning all brokers are assumed reachable and the preflight check
        is skipped. The ZeroMQ transport returns a concrete set so execution can
        refuse to open a one-sided position when an EA is missing.
        """
        ...

    async def open_order(
        self, broker_id: uuid.UUID, command: OpenOrderCommand, *, request_id: str
    ) -> OrderResult:
        """Place a market order on the given broker. Raises TransportError on
        delivery/timeout failure."""
        ...

    async def close_order(
        self, broker_id: uuid.UUID, ticket: int, *, request_id: str
    ) -> OrderResult:
        """Close a position by ticket on the given broker."""
        ...
