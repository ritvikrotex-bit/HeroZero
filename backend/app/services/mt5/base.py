"""The single seam between the Python brain and the MT5 'hands'.

`MT5ExecutionClient` is the only interface business logic uses to talk to a broker.
Today it is backed by `MockMT5Client`; later a `RealMT5Client` will bridge to the MQL5
EA without any change to the services that depend on this protocol.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class MT5Credentials:
    login: str
    password: str
    server: str
    leverage: int = 100


@dataclass(frozen=True)
class ConnectionResult:
    connected: bool
    message: str
    server_time: datetime | None = None
    latency_ms: float | None = None


@dataclass(frozen=True)
class AccountInfo:
    balance: float
    equity: float
    margin: float
    free_margin: float
    margin_level: float | None
    currency: str
    server_time: datetime


@runtime_checkable
class MT5ExecutionClient(Protocol):
    """Contract every MT5 client (mock or real) must satisfy."""

    async def test_connection(self, creds: MT5Credentials) -> ConnectionResult:
        """Attempt to log in and return connectivity + round-trip latency."""
        ...

    async def account_info(self, creds: MT5Credentials) -> AccountInfo:
        """Return balance / equity / margin and the broker server time."""
        ...

    async def server_time(self, creds: MT5Credentials) -> datetime:
        """Return the broker's current server time (used for news-offset timing)."""
        ...
