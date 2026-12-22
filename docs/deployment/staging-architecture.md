# Phase 9 staging architecture recommendation

No external resources were provisioned. This is the recommended cost-conscious design for an isolated EDR staging environment.

## Recommended option: one managed application platform plus managed data services

Use Render for the Django web service, Celery worker and Celery Beat; Render PostgreSQL for staging data; Render Key Value/Redis for the broker; Cloudflare R2 for private S3-compatible media; Vercel for the Next.js frontend; and Sentry for error monitoring. Connect each service with staging-only credentials and a staging subdomain.

This has the lowest operational burden for the current repository because the backend already has a `Procfile`, Celery commands and production settings. It also gives separate process types for web, worker and Beat without maintaining a VM. Render currently lists small managed PostgreSQL at $6/month and its example web service at $7/month; Redis-compatible pricing is capacity-based. Cloudflare R2 is S3-compatible and has no egress fees, but its storage/operation pricing must be checked before provisioning. Vercel lists Hobby at $0 and Pro at $20/month, subject to limits and applicable taxes. Verify all prices at purchase time. [Render pricing](https://render.com/pricing), [Vercel pricing](https://vercel.com/pricing), [Cloudflare R2 pricing](https://developers.cloudflare.com/r2/pricing/).

## Alternatives

| Option | Cost/complexity | Assessment |
| --- | --- | --- |
| Single VPS with Docker Compose | Lowest fixed cost, highest operational responsibility | Acceptable for a technical operator, but backups, TLS, monitoring, Redis/Postgres upgrades and process recovery become EDR responsibilities. |
| Render for all backend services + Vercel frontend | Moderate recurring cost, low operations | Recommended for staging; simple process isolation and HTTPS, with managed database/Redis. |
| AWS ECS/RDS/ElastiCache/S3 + Vercel | Highest complexity and potentially highest cost | Better for a mature production platform, unnecessary for first staging unless AWS is already an approved organization standard. |

## Required service layout

- `staging.edr.example` — Next.js frontend.
- `api-staging.edr.example` — Django API and protected download endpoints.
- Managed staging PostgreSQL — private networking and automated backups.
- Managed staging Redis — TLS connection, separate namespace/database.
- Django web, Celery worker and Celery Beat — separate services using the same immutable backend release.
- Private R2/S3 bucket — no public access; signed/authorized downloads only.
- Sentry projects or environments — `edr-staging`, with PII disabled.

## Approval required before deployment

Provide the approved hosting provider, staging domain/DNS access, non-production database and Redis credentials, private bucket credentials, and Sentry DSN. Do not reuse production credentials or create paid resources without explicit authorization.
