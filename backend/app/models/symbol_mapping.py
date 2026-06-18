"""Symbol mapping: translate a canonical symbol to each broker's symbol."""
from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.broker_pair import BrokerPair
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class SymbolMapping(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "symbol_mappings"
    __table_args__ = (
        UniqueConstraint(
            "broker_pair_id", "base_symbol", name="uq_symbol_mapping_pair_base"
        ),
    )

    broker_pair_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("broker_pairs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Canonical symbol (matches NewsEvent.symbol), e.g. XAUUSD.
    base_symbol: Mapped[str] = mapped_column(String(40), nullable=False)
    # Broker-specific symbols, e.g. broker A "XAUUSD", broker B "GOLD".
    broker_a_symbol: Mapped[str] = mapped_column(String(40), nullable=False)
    broker_b_symbol: Mapped[str] = mapped_column(String(40), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    broker_pair: Mapped[BrokerPair] = relationship(
        BrokerPair, back_populates="symbol_mappings"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<SymbolMapping {self.base_symbol}: "
            f"{self.broker_a_symbol}/{self.broker_b_symbol}>"
        )
