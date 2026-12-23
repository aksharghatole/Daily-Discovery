"""Add hosted account columns and refresh-token sessions.

Revision ID: 20261223_auth_accounts
Revises: 20260910_generation_runs
"""
from alembic import op
import sqlalchemy as sa

revision = "20261223_auth_accounts"
down_revision = "20260910_generation_runs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("email", sa.String(255), nullable=True))
    op.add_column("users", sa.Column("password_hash", sa.String(255), nullable=True))
    op.add_column("users", sa.Column("display_name", sa.String(120), nullable=True))
    op.add_column("users", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("users", sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()))

    # Keep all legacy rows and their user-owned data on the same IDs.
    op.execute("""
        UPDATE users
        SET email = 'local-migrated-' || CAST(id AS VARCHAR(20)) || '@daily-discovery.local'
        WHERE email IS NULL OR email = ''
    """)
    op.execute("""
        UPDATE users
        SET email = 'local@daily-discovery.local'
        WHERE id = (
            SELECT MIN(id) FROM users
            WHERE email LIKE 'local-migrated-%@daily-discovery.local'
        )
        AND NOT EXISTS (
            SELECT 1 FROM users WHERE email = 'local@daily-discovery.local'
        )
    """)
    op.execute("UPDATE users SET updated_at = COALESCE(updated_at, CURRENT_TIMESTAMP)")

    with op.batch_alter_table("users") as batch:
        batch.alter_column("email", existing_type=sa.String(255), nullable=False)
        batch.alter_column(
            "updated_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        )

    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("refresh_token_hash", sa.String(255), nullable=False),
        sa.Column("device_name", sa.String(120), nullable=True),
        sa.Column("platform", sa.String(80), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "refresh_token_hash", name="uq_user_refresh_hash"),
    )
    op.create_index("ix_user_sessions_user_expires", "user_sessions", ["user_id", "expires_at"])
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_user_sessions_user_id", table_name="user_sessions")
    op.drop_index("ix_user_sessions_user_expires", table_name="user_sessions")
    op.drop_table("user_sessions")
    op.drop_index("ix_users_email", table_name="users")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("is_admin")
        batch.drop_column("is_active")
        batch.drop_column("last_login_at")
        batch.drop_column("updated_at")
        batch.drop_column("display_name")
        batch.drop_column("password_hash")
        batch.drop_column("email")
