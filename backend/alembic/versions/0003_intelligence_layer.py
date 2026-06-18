"""intelligence layer: news_events, broker_pairs, symbol_mappings,
strategies, entry_schedules

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-18

Enum columns are varchar-backed (values validated at the API boundary by
Pydantic and, under the ORM, by SQLAlchemy Enum CHECK constraints) to keep the
schema portable across PostgreSQL and SQLite.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _ts_columns() -> list[sa.Column]:
    return [
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    op.create_table(
        "news_events",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("impact", sa.String(length=16), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("symbol", sa.String(length=40), nullable=False),
        sa.Column("utc_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        *_ts_columns(),
    )
    op.create_index("ix_news_events_utc_time", "news_events", ["utc_time"])
    op.create_index("ix_news_events_is_active", "news_events", ["is_active"])

    op.create_table(
        "broker_pairs",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False, unique=True),
        sa.Column(
            "broker_a_id", sa.Uuid(), sa.ForeignKey("brokers.id"), nullable=False
        ),
        sa.Column(
            "broker_b_id", sa.Uuid(), sa.ForeignKey("brokers.id"), nullable=False
        ),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.CheckConstraint("broker_a_id <> broker_b_id", name="ck_broker_pair_distinct"),
        *_ts_columns(),
    )

    op.create_table(
        "symbol_mappings",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "broker_pair_id",
            sa.Uuid(),
            sa.ForeignKey("broker_pairs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("base_symbol", sa.String(length=40), nullable=False),
        sa.Column("broker_a_symbol", sa.String(length=40), nullable=False),
        sa.Column("broker_b_symbol", sa.String(length=40), nullable=False),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.UniqueConstraint(
            "broker_pair_id", "base_symbol", name="uq_symbol_mapping_pair_base"
        ),
        *_ts_columns(),
    )
    op.create_index(
        "ix_symbol_mappings_broker_pair_id", "symbol_mappings", ["broker_pair_id"]
    )

    op.create_table(
        "strategies",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column(
            "broker_pair_id",
            sa.Uuid(),
            sa.ForeignKey("broker_pairs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "symbol_mapping_id",
            sa.Uuid(),
            sa.ForeignKey("symbol_mappings.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("direction", sa.String(length=16), nullable=False),
        sa.Column("entry_offset_seconds", sa.Integer(), nullable=False),
        sa.Column("exit_method", sa.String(length=16), nullable=False),
        sa.Column("exit_offset_seconds", sa.Integer(), nullable=True),
        sa.Column(
            "is_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        *_ts_columns(),
    )
    op.create_index("ix_strategies_broker_pair_id", "strategies", ["broker_pair_id"])
    op.create_index(
        "ix_strategies_symbol_mapping_id", "strategies", ["symbol_mapping_id"]
    )
    op.create_index("ix_strategies_is_enabled", "strategies", ["is_enabled"])

    op.create_table(
        "entry_schedules",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "news_event_id",
            sa.Uuid(),
            sa.ForeignKey("news_events.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "strategy_id",
            sa.Uuid(),
            sa.ForeignKey("strategies.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "broker_pair_id",
            sa.Uuid(),
            sa.ForeignKey("broker_pairs.id"),
            nullable=False,
        ),
        sa.Column("direction", sa.String(length=16), nullable=False),
        sa.Column("base_symbol", sa.String(length=40), nullable=False),
        sa.Column("entry_offset_seconds", sa.Integer(), nullable=False),
        sa.Column("exit_method", sa.String(length=16), nullable=False),
        sa.Column("exit_offset_seconds", sa.Integer(), nullable=True),
        # broker A leg
        sa.Column(
            "broker_a_id", sa.Uuid(), sa.ForeignKey("brokers.id"), nullable=False
        ),
        sa.Column("broker_a_symbol", sa.String(length=40), nullable=False),
        sa.Column("broker_a_side", sa.String(length=16), nullable=True),
        sa.Column("broker_a_utc_offset_minutes", sa.Integer(), nullable=False),
        sa.Column(
            "broker_a_server_news_time", sa.DateTime(timezone=False), nullable=False
        ),
        sa.Column(
            "broker_a_server_entry_time", sa.DateTime(timezone=False), nullable=False
        ),
        # broker B leg
        sa.Column(
            "broker_b_id", sa.Uuid(), sa.ForeignKey("brokers.id"), nullable=False
        ),
        sa.Column("broker_b_symbol", sa.String(length=40), nullable=False),
        sa.Column("broker_b_side", sa.String(length=16), nullable=True),
        sa.Column("broker_b_utc_offset_minutes", sa.Integer(), nullable=False),
        sa.Column(
            "broker_b_server_news_time", sa.DateTime(timezone=False), nullable=False
        ),
        sa.Column(
            "broker_b_server_entry_time", sa.DateTime(timezone=False), nullable=False
        ),
        # UTC reference times
        sa.Column("news_time_utc", sa.DateTime(timezone=True), nullable=False),
        sa.Column("entry_time_utc", sa.DateTime(timezone=True), nullable=False),
        sa.Column("exit_time_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status", sa.String(length=16), nullable=False, server_default="pending"
        ),
        sa.UniqueConstraint(
            "news_event_id", "strategy_id", name="uq_entry_schedule_news_strategy"
        ),
        *_ts_columns(),
    )
    op.create_index(
        "ix_entry_schedules_news_event_id", "entry_schedules", ["news_event_id"]
    )
    op.create_index(
        "ix_entry_schedules_strategy_id", "entry_schedules", ["strategy_id"]
    )
    op.create_index(
        "ix_entry_schedules_entry_time_utc", "entry_schedules", ["entry_time_utc"]
    )
    op.create_index("ix_entry_schedules_status", "entry_schedules", ["status"])


def downgrade() -> None:
    op.drop_table("entry_schedules")
    op.drop_table("strategies")
    op.drop_table("symbol_mappings")
    op.drop_table("broker_pairs")
    op.drop_table("news_events")
