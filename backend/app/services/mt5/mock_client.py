"""Deterministic-ish mock MT5 client for development without real broker terminals.

It simulates network latency and derives plausible account figures from the login so
the same broker yields stable-but-distinct numbers. A login containing 'fail' simulates
a rejected connection so the error path is testable from the UI.
"""
from __future__ import annotations

import asyncio
import random
from datetime import datetime, timezone

from app.services.mt5.base import (
    AccountInfo,
    ConnectionResult,
    MT5Credentials,
)


class MockMT5Client:
    """In-memory simulation of an MT5 terminal connection."""

    def __init__(self, *, min_latency_ms: float = 20.0, max_latency_ms: float = 180.0):
        self._min_latency_ms = min_latency_ms
        self._max_latency_ms = max_latency_ms

    async def _simulate_latency(self) -> float:
        latency_ms = random.uniform(self._min_latency_ms, self._max_latency_ms)
        await asyncio.sleep(latency_ms / 1000)
        return latency_ms

    def _seed(self, creds: MT5Credentials) -> random.Random:
        return random.Random(f"{creds.login}@{creds.server}")

    async def test_connection(self, creds: MT5Credentials) -> ConnectionResult:
        latency_ms = await self._simulate_latency()
        if "fail" in creds.login.lower():
            return ConnectionResult(
                connected=False,
                message="Invalid account or server unreachable (simulated).",
                latency_ms=round(latency_ms, 1),
            )
        return ConnectionResult(
            connected=True,
            message="Connected (simulated MT5 terminal).",
            server_time=datetime.now(timezone.utc),
            latency_ms=round(latency_ms, 1),
        )

    async def account_info(self, creds: MT5Credentials) -> AccountInfo:
        await self._simulate_latency()
        rng = self._seed(creds)
        balance = round(rng.uniform(5_000, 100_000), 2)
        # Simulate a small floating P/L on open exposure.
        equity = round(balance * rng.uniform(0.96, 1.05), 2)
        used_margin = round(equity * rng.uniform(0.05, 0.35), 2)
        free_margin = round(equity - used_margin, 2)
        margin_level = round((equity / used_margin) * 100, 2) if used_margin else None
        return AccountInfo(
            balance=balance,
            equity=equity,
            margin=used_margin,
            free_margin=free_margin,
            margin_level=margin_level,
            currency="USD",
            server_time=datetime.now(timezone.utc),
        )

    async def server_time(self, creds: MT5Credentials) -> datetime:
        await self._simulate_latency()
        return datetime.now(timezone.utc)
