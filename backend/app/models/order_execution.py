"""OrderExecution: the result of sending one order leg to a broker EA.

Two of these (broker A + broker B) are produced when an EntrySchedule is
executed. This records what was sent and what came back — not analytics.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import ExecutionStatus, OrderSide
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


def _enum(py_enum, name: str):
    return Enum(
        py_enum,
        name=name,
        native_enum=False,
        length=16,
        values_callable=lambda e: [m.value for m in e],
    )


class OrderExecution(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "order_executions"

    entry_schedule_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("entry_schedules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    broker_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("brokers.id"), nullable=False, index=True
    )
    # "a" or "b" — which leg of the pair this order is.
    broker_role: Mapped[str] = mapped_column(String(1), nullable=False)

    symbol: Mapped[str] = mapped_column(String(40), nullable=False)
    side: Mapped[OrderSide] = mapped_column(_enum(OrderSide, "order_side"), nullable=False)
    volume: Mapped[float] = mapped_column(Float, nullable=False)

    status: Mapped[ExecutionStatus] = mapped_column(
        _enum(ExecutionStatus, "execution_status"),
        nullable=False,
        default=ExecutionStatus.PENDING,
        index=True,
    )
    request_id: Mapped[str] = mapped_column(String(64), nullable=False)
    ticket: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    close_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<OrderExecution {self.broker_role} {self.side.value} {self.symbol} "
            f"{self.status.value} ticket={self.ticket}>"
        )
