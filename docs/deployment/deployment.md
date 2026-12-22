# Deployment

Frontend: Vercel, root directory `frontend`, set NEXT_PUBLIC_API_BASE_URL.
Backend: Python host, install requirements, migrate, start `gunicorn config.wsgi:application`.
Database: managed PostgreSQL with backups and restore testing.
Files: private S3-compatible object storage; issue short-lived signed links only after backend authorization.

## Required production environment

Set these explicitly; startup fails with `ImproperlyConfigured` when missing or unsafe:

- `DJANGO_ENV=production`
- `DJANGO_DEBUG=False`
- `DJANGO_SECRET_KEY` - at least 50 characters, high entropy, not a known dev/weak value
- `DJANGO_ALLOWED_HOSTS` - explicit comma-separated hosts, never `*`
- `FRONTEND_ORIGIN` - the https frontend origin
- `CSRF_TRUSTED_ORIGINS` - optional comma-separated list; derived from `FRONTEND_ORIGIN` otherwise
- `DATABASE_URL` - PostgreSQL connection string

With `DJANGO_ENV=production`, settings enable `SECURE_SSL_REDIRECT`, secure session/CSRF
cookies, HSTS (1 year), `SECURE_PROXY_SSL_HEADER` and `X_FRAME_OPTIONS=DENY`. The
frontend origin is added to CORS and the trusted CSRF origins. Debug is never enabled.

## Release checks

```bash
cd backend
python manage.py check
DJANGO_ENV=production DJANGO_DEBUG=False DJANGO_SECRET_KEY=... \
  DJANGO_ALLOWED_HOSTS=example.com FRONTEND_ORIGIN=https://app.example.com \
  python manage.py check --deploy
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py test
```

Run `migrate` against a copy of production data first; Phase 1 migrations are additive but
trigger migrations replace guard triggers. Back up before deploying. `flush` / destructive
resets will fail while immutability triggers exist and must not be used on live data.

Before production: legal review, verify project facts and approvals, privacy/terms review,
MFA for privileged accounts, rotate secrets, HTTPS, secure cookies, CORS/CSRF, backups,
permission tests, financial controls and security testing. Also add equivalent triggers if
you ever use a database vendor other than SQLite/PostgreSQL (they are skipped silently).

## Frontend and demo data

- Set `NEXT_PUBLIC_API_URL` for the frontend (e.g. `https://api.example.com/api/v1`). It
  defaults to `http://localhost:8000/api/v1` in local development.
- `python manage.py seed_demo` creates clearly-labelled demo projects and a DRAFT plan.
  `--with-accounts` also creates dev-only logins (password `DemoPass!2345`). Never run
  `--with-accounts` in production, and never seed real financial data as demo.
- The frontend build must pass `npm run lint`, `npm run typecheck` and `npm run build`.
- SQLite tests use a file-based test database (`backend/test_db.sqlite3`) so concurrency
  tests are deterministic. It is created and destroyed by the test runner; do not commit it.
- Public endpoints are throttled (`public_enquiry` 10/hour, `public_calculator` 120/hour,
  `auth` 30/hour per scope). Tune via `DEFAULT_THROTTLE_RATES` for real traffic.

