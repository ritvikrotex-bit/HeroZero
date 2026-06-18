"""create brokers table

Revision ID: 0001
Revises:
Create Date: 2026-06-18

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    broker_status = postgresql.ENUM(
        "active", "inactive", "error", name="broker_status"
    )
    broker_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "brokers",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("mt5_login", sa.String(length=64), nullable=False),
        sa.Column("password_encrypted", sa.String(length=512), nullable=False),
        sa.Column("server", sa.String(length=255), nullable=False),
        sa.Column("leverage", sa.Integer(), nullable=False, server_default="100"),
        sa.Column(
            "status",
            broker_status,
            nullable=False,
            server_default="inactive",
        ),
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
    op.create_index("ix_brokers_status", "brokers", ["status"])


def downgrade() -> None:
    op.drop_index("ix_brokers_status", table_name="brokers")
    op.drop_table("brokers")
    postgresql.ENUM(name="broker_status").drop(op.get_bind(), checkfirst=True)
