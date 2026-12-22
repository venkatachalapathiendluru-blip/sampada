# Phase 8 staging readiness checklist

This checklist records only checks performed in the current workspace. A local disposable run is not an external staging deployment.

| Area | Result | Evidence / gap |
| --- | --- | --- |
| Django application and migrations | PASS | Fresh temporary SQLite database migrated successfully. |
| PostgreSQL staging database | BLOCKED | No staging `DATABASE_URL` or PostgreSQL deployment credentials configured. |
| Redis connectivity | PASS (local) | Redis responded to a local ping; no staging Redis endpoint configured. |
| Celery task registration | PASS (local) | Reservation expiry task completed in eager mode with no expired rows. |
| Celery worker and Beat processes | NOT VERIFIED | No staging worker/Beat process or supervisor configuration was available. |
| Private S3 media | BLOCKED | No `MEDIA_STORAGE=s3` bucket or credentials configured. |
| Authorized document download | PASS in code/tests | Customer/admin endpoints enforce ownership/role checks; live object-storage verification remains pending. |
| Frontend-to-backend communication | PASS (local) | Local Next.js and Django services communicated during Playwright run. |
| HTTPS/CORS/CSRF production profile | NOT VERIFIED live | Production settings and placeholder `check --deploy` run; no HTTPS staging URL exists. |
| Sentry | CONFIGURED, NOT CONNECTED | SDK wiring is optional and no DSN is present. |
| Browser E2E | PASS (local disposable) | 9/9 existing portal tests passed on a fresh temporary database. |
| Backup and restore | NOT VERIFIED | Documentation exists; no staging backup provider or restore target is configured. |

## DRF Spectacular warnings

The existing `W001` operation-ID collisions are documentation/schema naming issues; Spectacular resolves them with suffixes and they do not change runtime routes. The `W002` messages are documentation coverage gaps for function-based API views without serializer metadata. They are not evidence of an API correctness failure, but should be reduced before publishing a strict OpenAPI contract. No warning was classified as a staging deployment blocker.
