# EDR GROUPS

EDR GROUPS PVT LTD is a property platform focused on clear, verified real-estate decisions, residential plots, developer partnerships and local property guidance in Tirupati.

Tagline: **BUILDING VALUE. CREATING TRUST.**

## Product overview

The application combines a Next.js public website and role-based portals with a Django REST Framework API. It supports reviewed property inventory, customer enquiries, CRM and agent workflows, developer partnerships, reservations and approval-gated proposed cashback workflows. Public pages show only published and reviewed information.

The proposed cashback workflow is illustrative and approval-gated. It is not a deposit, investment product, guarantee or unconditional payment commitment.

## Repository structure

```text
frontend/   Next.js 14, TypeScript, Tailwind UI and customer/role portals
backend/    Django, DRF, PostgreSQL-ready data and business workflows
infra/      Local PostgreSQL and Redis compose configuration
tests/      Backend, frontend and browser validation
docs/       Architecture, deployment, operations, security and business docs
run.sh      Local development launcher
```

## Local setup

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo --with-accounts
python manage.py runserver
```

API health: `http://127.0.0.1:8000/api/v1/health/`  
Admin: `http://127.0.0.1:8000/admin/`  
API docs: `http://127.0.0.1:8000/api/docs/`

### Frontend

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

Open `http://localhost:3000`. Set `NEXT_PUBLIC_API_URL` or the existing compatible `NEXT_PUBLIC_API_BASE_URL` when the API is not on the default local address. Set `NEXT_PUBLIC_SITE_URL` for canonical metadata and social previews.

### Local services

```bash
docker compose -f infra/docker-compose.yml up -d
```

The compose identifiers and database names are retained for local-data compatibility. Do not reuse the local compose volumes for production.

## Validation

```bash
cd backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test

cd ../frontend
npm test
npm run lint
npm run typecheck
npm run build
```

Browser portal coverage is documented in `tests/browser/README.md` and is run against disposable data only.

## Configuration and security

Production configuration is fail-closed: use an explicit secret, non-wildcard hosts, HTTPS frontend origin, secure cookies, private media storage and separate credentials. Never commit `.env` files or real customer, payment or legal-document data.

See:

- `docs/architecture/system-architecture.md`
- `docs/deployment/production-deployment.md`
- `docs/deployment/staging-architecture.md`
- `docs/operations/backup-and-restore.md`
- `docs/security/access-control.md`
- `docs/branding/brand-guidelines.md`

## Brand and compatibility policy

EDR GROUPS PVT LTD is used for the application shell, portals, administration, documents and operational communications. Historical legal, financial, audit and transaction records are not rewritten.

Technical identifiers such as Django app/import paths, database tables and columns, migrations, Redis/Celery names, storage keys and the legacy token key are intentionally preserved unless a future migration explicitly proves it is safe. This keeps existing records and sessions compatible.

The workspace currently has no Git metadata or remote configured, so the requested filesystem rename to `/home/venkat/edr-groups` has not been executed. Perform that rename only from a separate parent directory after stopping services, updating IDE/container paths and validating the complete test suite.
