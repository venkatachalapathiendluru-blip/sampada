# EDR GROUPS PVT LTD production deployment

This runbook assumes a managed PostgreSQL database, private S3-compatible media storage, Redis, a Django web process, one Celery worker and one Celery Beat scheduler. Do not copy production secrets into the repository.

## Required configuration

Backend variables: `DJANGO_ENV=production`, `DJANGO_DEBUG=False`, a unique `DJANGO_SECRET_KEY` of at least 50 characters, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`, `FRONTEND_ORIGIN`, `CSRF_TRUSTED_ORIGINS`, `MEDIA_STORAGE=s3`, `AWS_STORAGE_BUCKET_NAME`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_REGION_NAME`, `REDIS_URL`, and optionally `SENTRY_DSN`, `SENTRY_ENVIRONMENT`, `SENTRY_TRACES_SAMPLE_RATE`.

Frontend variables: `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_SITE_URL` must be HTTPS URLs for the deployed API and site. `NEXT_PUBLIC_WHATSAPP_NUMBER` is optional and must be the configured business destination. `NEXT_PUBLIC_SENTRY_DSN`, `NEXT_PUBLIC_SENTRY_ENVIRONMENT` and `NEXT_PUBLIC_SENTRY_TRACES_SAMPLE_RATE` enable browser monitoring when configured.

## Release commands

```bash
cd backend
python manage.py check --deploy
python manage.py migrate --noinput
python manage.py collectstatic --noinput
gunicorn config.wsgi:application
celery -A config worker --loglevel=INFO
celery -A config beat --loglevel=INFO
```

Build the frontend with `npm ci && npm run build`, then serve it with the platform's configured Next.js start command. Run the smoke test in `docs/operations/production-smoke-test.md` only after HTTPS, DNS, database, Redis and private media storage are configured.

The current workspace has not been connected to a production provider. Deployment is therefore not claimed complete until those manual configuration steps and a real smoke test have passed.
