"""Prevent overlapping confirmed bookings at the database boundary.

Revision ID: c91d3a6e4b20
Revises: b4c7e82d1f03
"""
from alembic import op


revision = "c91d3a6e4b20"
down_revision = "b4c7e82d1f03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE payments ADD COLUMN attempt_number integer")
    op.execute(
        """
        WITH numbered_attempts AS (
            SELECT id, row_number() OVER (
                PARTITION BY booking_id ORDER BY created_at, id
            ) AS attempt_number
            FROM payments
        )
        UPDATE payments AS payment
        SET attempt_number = numbered_attempts.attempt_number
        FROM numbered_attempts
        WHERE payment.id = numbered_attempts.id
        """
    )
    op.execute(
        "ALTER TABLE payments ALTER COLUMN attempt_number SET DEFAULT 1, "
        "ALTER COLUMN attempt_number SET NOT NULL"
    )
    op.execute(
        "ALTER TABLE payments ADD CONSTRAINT positive_payment_attempt "
        "CHECK (attempt_number > 0)"
    )
    op.execute(
        "ALTER TABLE payments ADD CONSTRAINT payment_booking_attempt "
        "UNIQUE (booking_id, attempt_number)"
    )
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute(
        """
        ALTER TABLE bookings
        ADD CONSTRAINT excl_bookings_table_time_no_overlap
        EXCLUDE USING gist (
            table_id WITH =,
            tstzrange(start_at, end_at, '[)') WITH &&
        )
        WHERE (status IN ('CONFIRMED', 'CHECKED_IN'))
        """
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE bookings DROP CONSTRAINT IF EXISTS excl_bookings_table_time_no_overlap"
    )
    op.execute("ALTER TABLE payments DROP CONSTRAINT IF EXISTS payment_booking_attempt")
    op.execute("ALTER TABLE payments DROP CONSTRAINT IF EXISTS positive_payment_attempt")
    op.execute("ALTER TABLE payments DROP COLUMN IF EXISTS attempt_number")
