"""authentication and master-data ownership

Revision ID: f3a9c120b641
Revises: d762c8f4e672
"""
from alembic import op
import sqlalchemy as sa

revision = "f3a9c120b641"
down_revision = "d762c8f4e672"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("organizations", sa.Column("owner_id", sa.Uuid(), nullable=True))
    op.add_column("organizations", sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False))
    op.add_column("cafe_tables", sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False))
    op.create_table(
        "auth_sessions",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("token_digest", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE", name="fk_auth_sessions_user_id_users"),
        sa.PrimaryKeyConstraint("id", name="pk_auth_sessions"),
        sa.UniqueConstraint("token_digest", name="uq_auth_sessions_token_digest"),
    )
    op.create_index("ix_auth_sessions_user_expiry", "auth_sessions", ["user_id", "expires_at"])
    op.create_index("ix_organizations_owner_id", "organizations", ["owner_id"])
    # Preserve existing organization rows by deriving their owner from existing OWNER membership.
    op.execute(sa.text("""UPDATE organizations o SET owner_id = (
        SELECT bm.user_id FROM branches b JOIN branch_memberships bm ON bm.branch_id=b.id
        WHERE b.organization_id=o.id AND bm.role='OWNER' ORDER BY b.id LIMIT 1)"""))
    op.execute(sa.text("""DO $$ BEGIN IF EXISTS (SELECT 1 FROM organizations WHERE owner_id IS NULL) THEN
        RAISE EXCEPTION 'Cannot migrate organizations without an OWNER membership'; END IF; END $$"""))
    op.alter_column("organizations", "owner_id", nullable=False)
    op.create_foreign_key("fk_organizations_owner_id_users", "organizations", "users", ["owner_id"], ["id"])


def downgrade() -> None:
    op.drop_constraint("fk_organizations_owner_id_users", "organizations", type_="foreignkey")
    op.drop_index("ix_organizations_owner_id", table_name="organizations")
    op.drop_table("auth_sessions")
    op.drop_column("cafe_tables", "is_active")
    op.drop_column("organizations", "is_active")
    op.drop_column("organizations", "owner_id")
