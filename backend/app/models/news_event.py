"""News event: a scheduled high-impact economic release (UTC-anchored)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import NewsImpact
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class NewsEvent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "news_events"

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    impact: Mapped[NewsImpact] = mapped_column(
        Enum(
            NewsImpact,
            name="news_impact",
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    # Free-text category such as NFP, CPI, FOMC, "Interest Rate Decision".
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    # Canonical/base symbol the release affects, e.g. XAUUSD. Mapped per broker later.
    symbol: Mapped[str] = mapped_column(String(40), nullable=False)
    utc_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true", index=True
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<NewsEvent {self.name} {self.symbol} @ {self.utc_time}>"
