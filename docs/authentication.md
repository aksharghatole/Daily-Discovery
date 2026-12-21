# Authentication

The FastAPI backend supports email/password accounts with Argon2 password
hashing, short-lived JWT access tokens, and revocable refresh-token sessions.

## Configuration

Set these values in `.env` for a deployed environment:

```env
JWT_SECRET_KEY=replace-with-a-long-random-secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=30
```

`JWT_SECRET_KEY` must be unique and must not use the development fallback.
Never commit `.env` or production secrets.

## Endpoints

- `POST /api/auth/register` creates an account and returns an access/refresh pair.
- `POST /api/auth/login` authenticates an account and creates a device session.
- `POST /api/auth/refresh` rotates an active refresh token.
- `POST /api/auth/logout` revokes the supplied refresh token.
- `GET /api/auth/me` returns the authenticated account.
- `POST /api/auth/change-password` changes the password and revokes sessions.

Set `APP_ENV=local` for local development. In this mode, the legacy Streamlit
workflow and local API may use the compatibility local user when no bearer
token is supplied. Bind local development servers to loopback.

Set `APP_ENV=hosted` for a hosted API. Hosted startup requires a non-default
`JWT_SECRET_KEY` of at least 32 characters and one or more exact HTTPS
`CORS_ORIGINS`. All user-owned API routes require a valid bearer access token;
missing or invalid credentials are rejected and never fall back to the local
compatibility user. Shared discovery catalog reads and health checks may remain
public because they do not resolve or mutate personal user state. Configure
TLS termination, a production ASGI server, rate limits, and secure secret
management at the hosting layer.