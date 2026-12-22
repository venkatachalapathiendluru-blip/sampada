# Remediation report

Date: 2026-12-10

Scope: resolve the P0/HIGH and actionable P1/MEDIUM findings in
`docs/archive/acceptance-audit.md` without redesigning the product, weakening Phase 1 controls,
resetting the database, deploying, or activating real financial operations.

## Outcome

All four HIGH findings and the operational MEDIUM findings are implemented and covered by
automated tests. Current verification is green:

| Check | Result |
|---|---|
| Backend tests | **127/127 pass** (200.66s), including 15 new remediation tests |
| Django checks | no issues |
| Migration drift | `makemigrations --check --dry-run` → no changes |
| Frontend tests | **4/4 pass** |
| Frontend typecheck | pass |
| Frontend lint | no warnings/errors |
| Frontend build | success; 41 static/dynamic route entries generated |

The audited verdict still applies: independent Indian legal, tax, regulatory and financial
review is required before activating or advertising financial terms. No real payment
collection, cashback disbursement or commission payout is enabled. `backend/db.sqlite3`
was not modified during remediation.

## Finding resolution

### HIGH 1 — customer statements page crash

- Added `frontend/lib/statement-summary.ts` to turn object/array/primitive statement
  summaries into labelled text without rendering raw objects.
- Updated `frontend/app/customer/statements/page.tsx` and the `AccountStatement` type.
- Added `frontend/lib/statement-summary.test.ts` (object, nested, null/primitive, empty
  value cases) and the `npm test` runner.

### HIGH 2 — UI application could not reach a cashback schedule

- `frontend/components/portal/application-form.tsx` now loads `/public/plans/`, requires an
  active plan, and submits `plan`.
- `PurchaseApplicationCreateSerializer.plan` is required; `submit_application` and
  `approve_purchase` require an `ACTIVE` plan.
- `generate_schedule` is idempotent, requires verified `PurchasePayment` coverage of the
  purchase amount, and snapshots `plan_version` / `plan_percentage`.
- Added journey and payment-coverage regression tests.

### HIGH 3 — cross-agent lead exposure

- Added nullable `Lead.agent` FK (`SET_NULL`, migration `crm/0003_lead_agent.py`).
- `_lead_scope` and `_can_access_lead` restrict AGENT list/dashboard/detail access to owned
  leads; SALES/ADMIN/OWNER keep the full queue.
- Added `agent/leads/<id>/` GET/PATCH with ownership enforcement and `IsLeadViewer`.
- `LeadSerializer` exposes read-only `agent` and `assigned_agent_label`.

### HIGH 4 — active plan terms mutable

- `CashbackPlan` now has `family_id` (UUID), `version`, and `supersedes`; terms freeze after
  the first approval.
- Model save/delete guards, QuerySet `update`/`bulk_update` guards, and SQLite/PostgreSQL
  triggers reject post-approval term changes and deletes.
- `create_cashback_plan_version` requires `plan.version`, copies terms into a new DRAFT
  version, links `supersedes`, and audits `CASHBACK_PLAN_VERSION_CREATED`.
- `CashbackPlanAdmin` is read-only after creation; `ApprovalRecordAdmin` remains read-only.
- Migration `compliance/0006_cashbackplan_versioning_and_term_freeze.py` reinstalls Phase 1
  activation triggers and the new term-freeze/no-delete triggers around the SQLite rebuild.

### MEDIUM 5 — stale mutation responses

Mutation views now capture the returned service object and serialize its refreshed state for
payment verification, cashback transitions, reversals, purchase review/rejection and related
admin actions. `service_error` maps permission failures to 403 and validation failures to
400.

### MEDIUM 6 — editable commission/referral admin

- `CommissionEntry.save()` rejects changes to amount, policy, or purchase after creation.
- `ReferralAdmin` and `CommissionEntryAdmin` are read-only with add/change/delete disabled.

### MEDIUM 7 — missing disbursement references and receipts

- Customer cashback page shows the payment reference.
- Added owner-scoped receipt listing/download endpoints and a transactions-page download
  action using authenticated blob download (`frontend/lib/api.ts`).

### MEDIUM 8 — missing operational surfaces

Added service-backed APIs and admin UI for:

- purchase review, payment recording/rejection, payment reversal request/approval;
- plan list/create/detail/approval/activate/deactivate/new-version;
- schedule listing, reconciliation list/reconcile, document list/verify;
- customer receipt listing/download.

### MEDIUM 9 — money normalization

`money()` quantizes to 2 decimal places with `ROUND_HALF_UP` while plan percentages remain
3dp in API serializers.

### LOW 10–12

- ADMIN payment-verification permission mismatch was corrected; unauthorized calls return
  403.
- Purchase, payment, compliance, reporting and partner admin classes are read-only or
  service-gated for financial artifacts.
- Informational admin routes remain informational; they are not represented as in-app CRUD.

## Key files

- `backend/apps/api/{views,serializers,urls,permissions}.py`
- `backend/apps/api/tests_remediation.py` (15 regression tests)
- `backend/apps/compliance/{models,services,admin}.py`
- `backend/apps/compliance/migrations/0006_cashbackplan_versioning_and_term_freeze.py`
- `backend/apps/cashback/{models,services}.py`
- `backend/apps/cashback/migrations/0002_cashbackschedule_plan_snapshot.py`
- `backend/apps/crm/models.py`, `backend/apps/crm/migrations/0003_lead_agent.py`
- `backend/apps/purchases/{services,admin}.py`
- `backend/apps/partners/{models,admin}.py`
- `backend/apps/reporting/{services,admin}.py`
- `frontend/lib/{statement-summary,statement-summary.test,api,types}.ts`
- `frontend/app/customer/{statements,cashback,transactions}/page.tsx`
- `frontend/components/portal/{application-form,portal-shell}.tsx`
- `frontend/app/admin/{purchases,payments,cashback,reconciliations,documents}/page.tsx`

## Verification commands

```bash
cd backend
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py test
.venv/bin/python manage.py test apps.api.tests_remediation --verbosity 2
```

```bash
cd frontend
npm test
npm run typecheck
npm run lint
npm run build
```

## Residual risks / next steps

- Run the full journey against a staging PostgreSQL instance to confirm trigger parity and
  migration behavior outside SQLite.
- Obtain independent legal/financial review of the cashback and commission terms before
  activation.
- Add browser-level E2E automation for the new admin flows; current coverage is
  API/service regression plus frontend type/lint/build checks.
- Review object-storage configuration and receipt/document access policies in deployment;
  this remediation validates application-level ownership rules only.
