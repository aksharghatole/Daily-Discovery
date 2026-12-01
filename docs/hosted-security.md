# Hosted backend security checklist

The FastAPI backend supports a local compatibility mode and a hosted mode. Use hosted mode only behind HTTPS and a production ASGI server; do not expose the development server with `--reload`.

## Required configuration

Set these values through the deployment platform's secret/environment settings:

- `APP_ENV=hosted`
- `JWT_SECRET_KEY`: a unique secret of at least 32 characters. Do not use the checked-in development fallback or commit the real value.
- `DATABASE_URL`: a durable database appropriate for the deployment. The default SQLite path is intended for local use and may not persist on ephemeral hosts.
- `CORS_ORIGINS`: a comma-separated allowlist of exact frontend origins. Do not use wildcard origins for an authenticated deployment.

Hosted startup rejects a missing, default, or too-short JWT secret. Rotate the secret through your deployment provider if it is exposed; changing it invalidates existing signed tokens. Keep credentials out of logs, issue reports, screenshots, and source control.

## Local development

Keep the backend bound to loopback for local work:

```sh
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

The README's sample using `0.0.0.0` exposes the development server to the network and should not be copied for a production deployment. Configure TLS termination, access controls, backups, and monitoring at the hosting layer.

## Before launch

- Confirm every user-owned endpoint requires an authenticated user in hosted mode.
- Verify anonymous requests are rejected and one user's records cannot be accessed by another.
- Use a private test database and synthetic accounts; never use production credentials in CI.
- Treat API docs and health endpoints as public only if their responses contain no user data.
