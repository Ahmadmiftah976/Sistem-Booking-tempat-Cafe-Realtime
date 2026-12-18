"""booking payment retry and expiration integrity indexes

Revision ID: b4c7e82d1f03
Revises: f3a9c120b641
"""
from alembic import op
import sqlalchemy as sa

revision = "b4c7e82d1f03"
down_revision = "f3a9c120b641"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint(
        "payment_transaction_reference", "payments", ["transaction_reference"]
    )
    op.create_index(
        "ix_payments_status_deadline", "payments", ["status", "deadline_at"]
    )
    op.create_index(
        "uq_payments_one_pending_per_booking",
        "payments",
        ["booking_id"],
        unique=True,
        postgresql_where=sa.text("status = 'PENDING'"),
    )


def downgrade() -> None:
    op.drop_index("uq_payments_one_pending_per_booking", table_name="payments")
    op.drop_index("ix_payments_status_deadline", table_name="payments")
    op.drop_constraint("payment_transaction_reference", "payments", type_="unique")
