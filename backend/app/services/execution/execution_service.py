"""ExecutionService — turns a prepared EntrySchedule into live orders.

For the MVP this means: place a market order on broker A and broker B (the
BUY A / SELL B legs the schedule already resolved), record each result, and
roll the schedule up to EXECUTED or FAILED. It can also close those positions.

It executes immediately when called; arming at the precomputed entry_time is a
later concern. No analytics, no P/L.
"""
from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entry_schedule import EntrySchedule
from app.models.enums import ExecutionStatus, OrderSide, ScheduleStatus
from app.models.order_execution import OrderExecution
from app.repositories.entry_schedule_repository import EntryScheduleRepository
from app.repositories.order_execution_repository import OrderExecutionRepository
from app.services.exceptions import DomainValidationError, EntityNotFoundError
from app.services.execution.base import (
    ExecutionTransport,
    OpenOrderCommand,
    OrderResult,
    TransportError,
)


@dataclass(frozen=True)
class _Leg:
    role: str
    broker_id: uuid.UUID
    symbol: str
    side: OrderSide | None


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ExecutionService:
    def __init__(self, session: AsyncSession, transport: ExecutionTransport):
        self.session = session
        self.transport = transport
        self.schedules = EntryScheduleRepository(session)
        self.executions = OrderExecutionRepository(session)

    # ---- read --------------------------------------------------------------
    def transport_status(self) -> dict:
        """Which transport is active and which broker EAs are connected — so an
        operator can confirm both legs are live before arming a schedule."""
        connected = self.transport.connected_broker_ids()
        return {
            "transport": self.transport.name(),
            "connected_brokers": (
                sorted(connected) if connected is not None else None
            ),
        }

    async def list_executions(
        self, *, entry_schedule_id: uuid.UUID | None = None
    ) -> Sequence[OrderExecution]:
        return await self.executions.list(entry_schedule_id=entry_schedule_id)

    async def get_execution(self, execution_id: uuid.UUID) -> OrderExecution:
        execution = await self.executions.get(execution_id)
        if execution is None:
            raise EntityNotFoundError("OrderExecution", execution_id)
        return execution

    # ---- execute -----------------------------------------------------------
    async def execute_schedule(
        self, schedule_id: uuid.UUID, *, volume: float, deviation_points: int
    ) -> tuple[EntrySchedule, list[OrderExecution]]:
        schedule = await self._require_schedule(schedule_id)

        if schedule.status == ScheduleStatus.EXECUTED:
            raise DomainValidationError("schedule already executed")
        existing_filled = await self.executions.list_filled_for_schedule(schedule_id)
        if existing_filled:
            raise DomainValidationError("schedule already has filled orders")

        legs = self._legs(schedule)
        for leg in legs:
            if leg.side is None:
                raise DomainValidationError(
                    "strategy direction does not resolve BUY/SELL sides "
                    "(CUSTOM); cannot execute"
                )

        self._preflight_connectivity(legs)

        results: list[OrderExecution] = []
        for leg in legs:
            results.append(
                await self._open_leg(schedule, leg, volume, deviation_points)
            )

        all_filled = all(e.status == ExecutionStatus.FILLED for e in results)
        if all_filled:
            schedule.status = ScheduleStatus.EXECUTED
        else:
            # A partial fill leaves naked, one-directional exposure right before
            # news. Auto-unwind: close whatever filled so both books end flat.
            await self._unwind_filled(results)
            schedule.status = ScheduleStatus.FAILED
        await self.session.flush()
        return schedule, results

    def _preflight_connectivity(self, legs: list[_Leg]) -> None:
        """Refuse to open anything unless every leg's EA is connected.

        This kills the most common cause of a one-sided position: firing while
        one broker's EA isn't attached/registered. Transports that can't report
        connectivity (the mock) return None and skip the check.
        """
        connected = self.transport.connected_broker_ids()
        if connected is None:
            return
        missing = [
            f"{leg.role}({leg.broker_id})"
            for leg in legs
            if str(leg.broker_id) not in connected
        ]
        if missing:
            raise DomainValidationError(
                "cannot execute — EA not connected for broker leg(s): "
                + ", ".join(missing)
            )

    async def _unwind_filled(self, results: list[OrderExecution]) -> None:
        for execution in results:
            if execution.status == ExecutionStatus.FILLED:
                await self._unwind_leg(execution)

    async def _unwind_leg(self, execution: OrderExecution) -> None:
        """Close a leg that filled while its pair did not. If the close itself
        fails the position is still open — flag it loudly for the operator."""
        if execution.ticket is None:  # pragma: no cover - filled implies a ticket
            return
        request_id = uuid.uuid4().hex
        try:
            result = await self.transport.close_order(
                execution.broker_id, execution.ticket, request_id=request_id
            )
        except TransportError as exc:
            execution.error_message = (
                f"AUTO-UNWIND FAILED (position still OPEN): {exc}"
            )
            return
        if result.ok:
            execution.status = ExecutionStatus.CLOSED
            execution.close_price = result.price
            execution.closed_at = _now()
            execution.error_message = "auto-unwound: opposite leg failed"
        else:
            execution.error_message = (
                "AUTO-UNWIND FAILED (position still OPEN): "
                + (result.error or "close rejected")
            )

    async def _open_leg(
        self,
        schedule: EntrySchedule,
        leg: _Leg,
        volume: float,
        deviation_points: int,
    ) -> OrderExecution:
        request_id = uuid.uuid4().hex
        execution = OrderExecution(
            entry_schedule_id=schedule.id,
            broker_id=leg.broker_id,
            broker_role=leg.role,
            symbol=leg.symbol,
            side=leg.side,
            volume=volume,
            status=ExecutionStatus.PENDING,
            request_id=request_id,
        )
        await self.executions.add(execution)

        command = OpenOrderCommand(
            symbol=leg.symbol,
            side=leg.side,
            volume=volume,
            deviation_points=deviation_points,
            comment=f"hz:{schedule.id}",
        )
        try:
            result = await self.transport.open_order(
                leg.broker_id, command, request_id=request_id
            )
        except TransportError as exc:
            self._apply_failure(execution, ExecutionStatus.ERROR, str(exc))
            return execution

        if result.ok:
            execution.status = ExecutionStatus.FILLED
            execution.ticket = result.ticket
            execution.price = result.price
            execution.completed_at = _now()
        else:
            self._apply_failure(
                execution, ExecutionStatus.REJECTED, result.error or "rejected"
            )
        await self.session.flush()
        return execution

    # ---- close -------------------------------------------------------------
    async def close_schedule(
        self, schedule_id: uuid.UUID
    ) -> tuple[EntrySchedule, list[OrderExecution]]:
        schedule = await self._require_schedule(schedule_id)
        filled = await self.executions.list_filled_for_schedule(schedule_id)
        if not filled:
            raise DomainValidationError("no filled orders to close for this schedule")

        closed: list[OrderExecution] = []
        for execution in filled:
            closed.append(await self._close_leg(execution))
        await self.session.flush()
        return schedule, closed

    async def _close_leg(self, execution: OrderExecution) -> OrderExecution:
        request_id = uuid.uuid4().hex
        if execution.ticket is None:  # pragma: no cover - filled implies a ticket
            self._apply_failure(execution, ExecutionStatus.ERROR, "missing ticket")
            return execution
        try:
            result: OrderResult = await self.transport.close_order(
                execution.broker_id, execution.ticket, request_id=request_id
            )
        except TransportError as exc:
            execution.error_message = str(exc)
            await self.session.flush()
            return execution

        if result.ok:
            execution.status = ExecutionStatus.CLOSED
            execution.close_price = result.price
            execution.closed_at = _now()
        else:
            execution.error_message = result.error or "close failed"
        await self.session.flush()
        return execution

    # ---- helpers -----------------------------------------------------------
    async def _require_schedule(self, schedule_id: uuid.UUID) -> EntrySchedule:
        schedule = await self.schedules.get(schedule_id)
        if schedule is None:
            raise EntityNotFoundError("EntrySchedule", schedule_id)
        return schedule

    @staticmethod
    def _legs(schedule: EntrySchedule) -> list[_Leg]:
        return [
            _Leg("a", schedule.broker_a_id, schedule.broker_a_symbol, schedule.broker_a_side),
            _Leg("b", schedule.broker_b_id, schedule.broker_b_symbol, schedule.broker_b_side),
        ]

    @staticmethod
    def _apply_failure(
        execution: OrderExecution, status: ExecutionStatus, message: str
    ) -> None:
        execution.status = status
        execution.error_message = message
        execution.completed_at = _now()
