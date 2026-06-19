"""order_executions (execution layer)

Revision ID: 0004
Revises: 0003
Create Date: 2026-06-19

Note: ScheduleStatus gained 'executed'/'failed' and there is a new
ExecutionStatus enum; both are varchar-backed, so no column-type change is
needed for entry_schedules.status.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "order_executions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "entry_schedule_id",
            sa.Uuid(),
            sa.ForeignKey("entry_schedules.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "broker_id", sa.Uuid(), sa.ForeignKey("brokers.id"), nullable=False
        ),
        sa.Column("broker_role", sa.String(length=1), nullable=False),
        sa.Column("symbol", sa.String(length=40), nullable=False),
        sa.Column("side", sa.String(length=16), nullable=False),
        sa.Column("volume", sa.Float(), nullable=False),
        sa.Column(
            "status", sa.String(length=16), nullable=False, server_default="pending"
        ),
        sa.Column("request_id", sa.String(length=64), nullable=False),
        sa.Column("ticket", sa.BigInteger(), nullable=True),
        sa.Column("price", sa.Float(), nullable=True),
        sa.Column("close_price", sa.Float(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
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
    )
    op.create_index(
        "ix_order_executions_entry_schedule_id",
        "order_executions",
        ["entry_schedule_id"],
    )
    op.create_index(
        "ix_order_executions_broker_id", "order_executions", ["broker_id"]
    )
    op.create_index("ix_order_executions_status", "order_executions", ["status"])


def downgrade() -> None:
    op.drop_table("order_executions")
