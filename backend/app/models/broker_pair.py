"""Broker pair: two brokers traded against each other (hero-zero legs)."""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.broker import Broker
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.symbol_mapping import SymbolMapping


class BrokerPair(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "broker_pairs"
    __table_args__ = (
        CheckConstraint("broker_a_id <> broker_b_id", name="ck_broker_pair_distinct"),
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    broker_a_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("brokers.id"), nullable=False
    )
    broker_b_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("brokers.id"), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    broker_a: Mapped[Broker] = relationship(Broker, foreign_keys=[broker_a_id])
    broker_b: Mapped[Broker] = relationship(Broker, foreign_keys=[broker_b_id])
    symbol_mappings: Mapped[list["SymbolMapping"]] = relationship(
        "SymbolMapping",
        back_populates="broker_pair",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<BrokerPair {self.name}>"
