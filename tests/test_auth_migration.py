import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

MIGRATION_PATH = Path(__file__).resolve().parents[1] / "alembic" / "versions" / "20261223_auth_accounts.py"


def _load_migration():
    spec = importlib.util.spec_from_file_location("auth_accounts_migration", MIGRATION_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_auth_migration_preserves_legacy_users_and_creates_session_storage():
    engine = sa.create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(sa.text("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                timezone VARCHAR(64) NOT NULL DEFAULT 'UTC',
                daily_notification_enabled BOOLEAN NOT NULL DEFAULT 0,
                preferred_categories JSON NOT NULL DEFAULT '[]',
                enabled_categories JSON NOT NULL DEFAULT '[]',
                daily_theme VARCHAR(40) NOT NULL DEFAULT 'Completely Random'
            )
        """))
        connection.execute(sa.text("""
            INSERT INTO users
                (id, timezone, daily_notification_enabled, preferred_categories, enabled_categories, daily_theme)
            VALUES
                (7, 'Europe/Paris', 1, '["Science"]', '["Science"]', 'Culture'),
                (11, 'Asia/Tokyo', 0, '["History"]', '["History"]', 'Random')
        """))

        with Operations.context(MigrationContext.configure(connection)):
            _load_migration().upgrade()

        rows = connection.execute(sa.text(
            "SELECT id, email, timezone, daily_notification_enabled, preferred_categories, "
            "enabled_categories, daily_theme, password_hash, display_name, is_active, "
            "is_admin, updated_at FROM users ORDER BY id"
        )).mappings().all()
        assert len(rows) == 2
        assert rows[0]["email"] == "local@daily-discovery.local"
        assert rows[1]["email"] == "local-migrated-11@daily-discovery.local"
        assert rows[0]["timezone"] == "Europe/Paris"
        assert rows[0]["daily_notification_enabled"] == 1
        assert rows[0]["preferred_categories"] == '["Science"]'
        assert rows[0]["enabled_categories"] == '["Science"]'
        assert rows[0]["daily_theme"] == "Culture"
        assert rows[1]["timezone"] == "Asia/Tokyo"
        assert rows[0]["password_hash"] is None
        assert rows[0]["display_name"] is None
        assert rows[0]["is_active"] == 1
        assert rows[0]["is_admin"] == 0
        assert rows[0]["updated_at"] is not None

        columns = {c["name"] for c in sa.inspect(connection).get_columns("user_sessions")}
        assert columns == {
            "id", "user_id", "refresh_token_hash", "device_name", "platform",
            "created_at", "last_used_at", "expires_at", "revoked_at",
        }
        connection.execute(sa.text(
            "INSERT INTO user_sessions (user_id, refresh_token_hash, expires_at) "
            "VALUES (7, 'synthetic-hash', CURRENT_TIMESTAMP)"
        ))
        try:
            connection.execute(sa.text(
                "INSERT INTO user_sessions (user_id, refresh_token_hash, expires_at) "
                "VALUES (7, 'synthetic-hash', CURRENT_TIMESTAMP)"
            ))
        except sa.exc.IntegrityError:
            pass
        else:
            raise AssertionError("duplicate refresh-token hashes must be rejected")
    engine.dispose()
