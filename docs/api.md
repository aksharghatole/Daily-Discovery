# Daily Discovery API

## Base URL

When running locally with Uvicorn:

- http://127.0.0.1:8000

## OpenAPI

FastAPI exposes the interactive API docs here:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Authentication and data ownership

The API has two explicit modes:

- `APP_ENV=local` (default): legacy Streamlit and local API workflows may use the local compatibility profile when no bearer token is supplied. Bind the development server to loopback.
- `APP_ENV=hosted`: every user-owned route requires a valid bearer **access** token. Missing, malformed, expired, inactive-user, and refresh-token credentials are rejected; hosted requests never fall back to the local profile.

Hosted startup requires a non-default `JWT_SECRET_KEY` containing at least 32 non-whitespace characters and exact HTTPS origins in `CORS_ORIGINS`. Configure a durable `DATABASE_URL` for deployment. Terminate TLS at the hosting layer, use a production ASGI server, configure rate limits and backups, and keep secrets out of source control and logs.

Obtain an access token using `POST /api/auth/register` or `POST /api/auth/login`, then send it on protected requests:

```http
Authorization: Bearer <access_token>
```

Shared catalog reads (`GET /api/discoveries`, `GET /api/discoveries/{date-or-id}`, `GET /api/generation/status`, and `GET /api/search`) and `GET /api/health` do not resolve or mutate personal user state and may be public. `GET /api/discoveries/today` and all favorites, history, quiz, statistics, recommendations, and settings routes are user-scoped.

## Endpoints

### Health

- GET /api/health
- Response: `{"status": "ok"}`

### Authentication

- POST /api/auth/register — create an account and return access/refresh tokens.
- POST /api/auth/login — authenticate and create a refresh-token session.
- POST /api/auth/refresh — rotate an active refresh token.
- POST /api/auth/logout — revoke the supplied refresh token.
- GET /api/auth/me — return the authenticated account.
- POST /api/auth/change-password — change password and revoke sessions.

### Discoveries

- GET /api/discoveries/today — personalized discovery set (user-scoped).
- GET /api/discoveries/{date} — shared catalog records for a date (public).
- GET /api/discoveries — shared catalog listing (public).
- GET /api/discoveries/{id} — shared catalog record (public).
- GET /api/generation/status — shared generation status (public).

Query parameters:

- date: ISO date string
- category: optional category filter
- limit: pagination limit, max 50
- offset: pagination offset

### Favorites

- POST /api/discoveries/{id}/favorite
- DELETE /api/discoveries/{id}/favorite
- GET /api/favorites

### History

- GET /api/history

### Quiz

- GET /api/quiz/today
- POST /api/quiz/submit

The quiz question response leaves `correct_answer` and `explanation` null before
submission. Submit answer letters using the question IDs as JSON object keys.
The submission response includes the score, correctness in question order, and
per-question `feedback` with the correct answer and explanation.

### Statistics

- GET /api/statistics
- GET /api/statistics/weekly

### Recommendations

- GET /api/recommendations

### Search

- GET /api/search?q=

Search is a public, global catalog search. It does not apply account preferences or record learning activity; use recommendations for personalized discovery.

### Settings

- GET /api/settings
- PUT /api/settings

All routes in Favorites, History, Quiz, Statistics, Recommendations, and
Settings are user-owned and require a bearer access token in hosted mode.
Search is a shared catalog read and remains public in hosted mode.

## Error behavior

- 400: bad request or invalid date
- 401: missing or invalid authentication, or inactive account
- 403: authenticated account lacks required permissions
- 404: resource not found
- 409: conflicting account resource
- 422: validation error
- 500: unexpected server error

Internal stack traces are not exposed to clients.

## Local development

Run the API on loopback:

```bash
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Streamlit remains available via:

```bash
streamlit run app.py
```
