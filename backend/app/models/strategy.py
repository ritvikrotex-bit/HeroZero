"""Strategy: a reusable hero-zero trade template bound to a pair + symbol mapping."""
from __future__ import annotations

import uuid

from sqlalchemy import Boolean, Enum, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.broker_pair import BrokerPair
from app.models.enums import ExitMethod, StrategyDirection
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.symbol_mapping import SymbolMapping


class Strategy(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "strategies"

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    broker_pair_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("broker_pairs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    symbol_mapping_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("symbol_mappings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    direction: Mapped[StrategyDirection] = mapped_column(
        Enum(
            StrategyDirection,
            name="strategy_direction",
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    # Seconds before news to enter (e.g. 30, 60, 120, 300, 600, or custom).
    entry_offset_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    exit_method: Mapped[ExitMethod] = mapped_column(
        Enum(
            ExitMethod,
            name="exit_method",
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
        default=ExitMethod.MANUAL,
    )
    # Required when exit_method == TIME_BASED: seconds after news to exit.
    exit_offset_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true", index=True
    )

    broker_pair: Mapped[BrokerPair] = relationship(BrokerPair)
    symbol_mapping: Mapped[SymbolMapping] = relationship(SymbolMapping)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Strategy {self.name} {self.direction.value}>"
