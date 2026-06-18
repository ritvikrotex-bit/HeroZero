"""Broker ORM model: a single MT5 account connection."""
from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class BrokerStatus(str, enum.Enum):
    """Lifecycle / connectivity state of a broker connection."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"


class Broker(Base):
    __tablename__ = "brokers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    mt5_login: Mapped[str] = mapped_column(String(64), nullable=False)
    # Encrypted at rest (Fernet token), never returned by the API.
    password_encrypted: Mapped[str] = mapped_column(String(512), nullable=False)
    server: Mapped[str] = mapped_column(String(255), nullable=False)
    leverage: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    status: Mapped[BrokerStatus] = mapped_column(
        Enum(
            BrokerStatus,
            name="broker_status",
            native_enum=True,
            # Store the str values ("active") rather than member names ("ACTIVE"),
            # matching the Postgres ENUM created in migration 0001.
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=BrokerStatus.INACTIVE,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Broker {self.name} ({self.mt5_login}@{self.server})>"
