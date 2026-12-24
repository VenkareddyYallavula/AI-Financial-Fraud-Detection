# Deployment

## Public site

The FastAPI application serves both the public landing page and authenticated workspace. Deploy the complete application to a Python-capable host such as Render or Railway.

The included `render.yaml` defines a FastAPI web service, PostgreSQL database, health check, and environment-variable wiring.

## Required environment variables

- `DATABASE_URL`: PostgreSQL connection URL.
- `SESSION_SECRET`: Long random server-side secret.
- `COOKIE_SECURE=true`: Required when deployed behind HTTPS.
- `CORS_ORIGINS`: Exact comma-separated frontend origins.
- `DEMO_ADMIN_EMAIL`: Optional configurable demo account email.
- `DEMO_ADMIN_PASSWORD`: Optional configurable demo account password.
- `APP_ENV=production`.

Never expose `DEMO_ADMIN_PASSWORD`, `SESSION_SECRET`, or `DATABASE_URL` to frontend code or repository documentation.

## HTTPS and cookies

Production deployments must terminate HTTPS and set `COOKIE_SECURE=true`. Session cookies are HttpOnly, SameSite=Lax, and expire after eight hours.

## Database initialization

```powershell
python scripts\initialize_database.py
```

For PostgreSQL, run database initialization with the production `DATABASE_URL` before accepting traffic.

## Verification

1. Confirm `/api/health` returns HTTP 200.
2. Confirm `/` is accessible without login.
3. Confirm `/app` redirects unauthenticated users to `/login`.
4. Confirm protected `/api/*` routes return 401 without a valid session.
5. Confirm the demo login is clearly labeled and restricted.
