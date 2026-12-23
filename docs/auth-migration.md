# Authentication Migration

The original application used a local profile. Account support adds email,
password hashes, account status, and revocable refresh-token sessions without
deleting the local profile or changing discovery ownership.

## SQLite compatibility

The SQLite initializer adds missing account columns to an existing local
users table. Existing preferences and user-owned records remain attached to
their original user ID. Back up the local database before testing an upgrade:

```bash
cp data/daily_discovery.db data/daily_discovery.db.bak
```

## PostgreSQL

Run the complete checked-in Alembic chain:

```bash
alembic upgrade head
```

The account migration adds the columns required by the current ORM and creates
the user_sessions table. Existing rows receive deterministic placeholder
emails; the lowest-ID legacy row becomes local@daily-discovery.local unless
that identity already exists. Password hashes remain empty, so legacy rows
cannot authenticate until an account migration or password setup flow is
provided. Preferences, favorites, history, quiz attempts, progress, and review
records are not reassigned.

Take a verified database backup before migration. Test against a disposable
copy first; do not run this migration against production without an approved
maintenance and rollback plan.

## Compatibility behavior

The Streamlit app continues to use the local profile. FastAPI requests without
a bearer token may use the local compatibility profile only when APP_ENV=local.
In APP_ENV=hosted, all user-owned API routes require a valid bearer access token;
anonymous requests never fall back to the local profile. Shared catalog reads
and health checks remain public only where they have no personal side effects.
