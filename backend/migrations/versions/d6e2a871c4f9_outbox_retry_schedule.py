"""Persist outbox retry scheduling without changing applied revisions.

Revision ID: d6e2a871c4f9
Revises: c91d3a6e4b20
"""
from alembic import op
import sqlalchemy as sa


revision = "d6e2a871c4f9"
down_revision = "c91d3a6e4b20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "realtime_outbox",
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_realtime_outbox_next_attempt",
        "realtime_outbox",
        ["published_at", "next_attempt_at", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_realtime_outbox_next_attempt", table_name="realtime_outbox")
    op.drop_column("realtime_outbox", "next_attempt_at")
