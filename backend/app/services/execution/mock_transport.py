"""In-memory mock transport so execution works (and is testable) without real
MT5 terminals. Simulates deterministic fills derived from the symbol.
"""
from __future__ import annotations

import asyncio
import random
import uuid

from app.services.execution.base import (
    ExecutionTransport,
    OpenOrderCommand,
    OrderResult,
)


class MockExecutionTransport(ExecutionTransport):
    def __init__(self, *, latency_ms: float = 10.0, reject_symbols: set[str] | None = None):
        self._latency_ms = latency_ms
        self._reject_symbols = reject_symbols or set()
        self._ticket_seq = 1_000_000

    def name(self) -> str:
        return "mock"

    def connected_broker_ids(self) -> set[str] | None:
        # The mock has no real connections; all brokers are assumed reachable.
        return None

    async def _sleep(self) -> None:
        if self._latency_ms:
            await asyncio.sleep(self._latency_ms / 1000)

    def _price_for(self, symbol: str) -> float:
        rng = random.Random(symbol)
        return round(rng.uniform(50, 5000), 2)

    def _next_ticket(self) -> int:
        self._ticket_seq += 1
        return self._ticket_seq

    async def open_order(
        self, broker_id: uuid.UUID, command: OpenOrderCommand, *, request_id: str
    ) -> OrderResult:
        await self._sleep()
        if command.symbol in self._reject_symbols:
            return OrderResult(ok=False, error="symbol rejected (simulated)")
        return OrderResult(
            ok=True, ticket=self._next_ticket(), price=self._price_for(command.symbol)
        )

    async def close_order(
        self, broker_id: uuid.UUID, ticket: int, *, request_id: str
    ) -> OrderResult:
        await self._sleep()
        return OrderResult(ok=True, ticket=ticket, price=round(random.uniform(50, 5000), 2))
