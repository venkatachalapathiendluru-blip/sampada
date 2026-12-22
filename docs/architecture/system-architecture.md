# Architecture

Use a modular monolith: Next.js App Router frontend, Django REST Framework backend, PostgreSQL source of truth, private object storage for sensitive documents. Deploy frontend to Vercel and backend to a Python application host.

Backend modules: accounts, projects, inventory, CRM/leads, bookings, payments, documents, registrations, partners/agents, commissions, compliance/cashback, support, reports and audit.

The backend owns all business rules. Frontend state is never authoritative for roles, payment verification, inventory availability, commission eligibility or cashback status.

Plot allocation must use database transactions and locking. Financial corrections must use reversal events rather than silently editing verified records. Future financial schemes remain disabled until legal and financial approval evidence is recorded.

## Phase 1 enforcement layers

Controlled operations flow through `apps.compliance.services` and
`apps.transactions.services`. Those services resolve the actor from the authenticated user,
check role permissions, open an atomic transaction, lock the target row, re-check state,
conditionally transition on the expected current status (so concurrent requests cannot both
win), write append-only audit events and return refreshed objects. `objects.create()` and
bulk `QuerySet.update()` calls bypass model `clean()`, so the same invariants are also
enforced with check constraints and database triggers. Admin classes are read-only or call
the services; `AuditEvent` and `ApprovalRecord` are immutable. Production configuration is
validated by `config.env.build_config` before settings are applied.

## Ownership and cashback layer (implemented)

Modules: `purchases`, `cashback`, `reporting`, plus the `apps.api` package.

- `apps.purchases.services` — submit/approve/reject applications, review, record/verify/
  reject `PurchasePayment` records and receipts, reversals, and document verification.
  Submission and approval require an `ACTIVE` cashback plan; approval books the allocation;
  the payment recorder and verifier must differ.
- `apps.compliance.services` — structured legal/financial approvals and
  `create_cashback_plan_version`. Approved plan terms are frozen; a term change creates a
  new version instead of mutating history.
- `apps.cashback.calculator` — Decimal-only plan math (`MONEY = 0.01`, `ROUND_HALF_UP`),
  final-instalment remainder adjustment, `serialize_plan`.
- `apps.cashback.services` — idempotent schedule generation (requires `ACTIVE` plan and
  verified payment coverage) and the instalment lifecycle: `mark_due`,
  `submit_for_approval`, `approve_instalment`, `record_disbursement` (independent actor),
  `request_reversal` / `approve_reversal`. Schedule rows snapshot plan version/percentage.
- `apps.reporting.services` — reconciliation records (`report.reconcile`).
- `apps.api` — token-auth and public/customer/agent/admin/owner endpoints. Public endpoints
  (projects, plans, calculator, enquiries) are `AllowAny` but throttled; everything else
  requires a token and a role. Operational admin routes cover purchase review, payments,
  plans/approvals, schedules, reconciliations, document verification and receipts.
  Server-side checks remain authoritative.

Frontend is a thin client: `lib/api.ts` (token storage + fetch), `lib/auth.tsx` (context),
`lib/protected.tsx` (`RoleGate`), `lib/use-api.ts` (data hook). The portal shell and
role-gated layouts are convenience only; the backend enforces access.

Cashback approval and disbursement are deliberately split so no single actor can both
authorise and pay an instalment. Schedule generation is blocked until the plan is active via
the Phase 1 structured approvals.

