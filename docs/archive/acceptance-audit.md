# Sampada Prime Estates — End-to-End Acceptance Audit

Date: 2026-12-10
Scope: customer journey, cashback math, payment lifecycle, role isolation, dashboard accuracy, all frontend routes, financial safety.
Environment: disposable SQLite DB at `/tmp/opencode/audit/audit_db.sqlite3`; backend `127.0.0.1:8001`; frontend dev `localhost:3000`. The repository database (`backend/db.sqlite3`) was **not modified** (mtime unchanged).

Audit constraints honored: no feature work, no redesign, no destructive changes to project data, no deployment, no real bank/payment operations, and no claim of completion for untested workflows.

## Verdict

**Security and deterministic backend foundations: PASS. Product is NOT yet production-ready for financial operations** because of four HIGH findings (statements page crash, UI application cannot produce a cashback schedule, cross-agent lead exposure, active-plan terms mutable via admin) and the absence of product surfaces for approvals/payment recording.

## Remediation status (implemented after the audit)

All four HIGH findings and the actionable MEDIUM findings were addressed without changing
the audit's original verdict. Independent production/financial review is still required.

| Finding | Status | Implementation / evidence |
|---|---|---|
| 1. Statements page crash | Fixed | `frontend/lib/statement-summary.ts` formats object summaries; `statement-summary.test.ts` covers object/nested/null summaries. |
| 2. UI application cannot reach a schedule | Fixed | Application UI requires an `ACTIVE` plan; API/serializer/service require it; schedule generation is gated on verified payment coverage. Journey test added. |
| 3. Cross-agent lead exposure | Fixed | `Lead.agent` FK; agent list/dashboard/detail scoped to owner; agent regression tests. |
| 4. Active plan terms mutable | Fixed | Plan version/family fields; model/QuerySet guards + DB term-freeze/no-delete triggers; new-version service. Raw-SQL and ORM tests added. |
| 5. Stale mutation responses | Fixed | Views serialize the returned post-transition objects. |
| 6. Commission/referral admin editable | Fixed | `CommissionEntry` field guard and read-only admin for commissions/referrals. |
| 7. Missing references/receipts | Fixed | Customer cashback reference column; receipt list/download API and UI. |
| 8. Missing operator surfaces | Fixed | Admin APIs/UI for payment recording, plan approvals/activation/versioning, review, schedules, reconciliations, documents. |
| 9. Money string normalization | Fixed | `money()` quantizes to 2dp with `ROUND_HALF_UP`. |
| 10. ADMIN payment verify returns 400 | Fixed | View/service permission alignment; unauthorized calls now return 403. |
| 12. Editable financial admin models | Addressed | Purchase/payment/compliance/reporting/partner admin classes are read-only or service-gated. |

Post-remediation verification (same repository, disposable test DB):

- Backend: `manage.py test` → **127/127 pass** (200.66s), including 15 new remediation tests.
- `manage.py check` → no issues; `makemigrations --check --dry-run` → no changes.
- Frontend: `npm test` → **4/4 pass**; `npm run typecheck`, `npm run lint`, `npm run build`
  → pass (41 static/dynamic route entries generated).
- The repository database `backend/db.sqlite3` was not modified.

See `docs/archive/remediation-report.md` for the detailed change/test report.

## Regression checks

| Check | Command | Result |
|---|---|---|
| Backend test suite | `manage.py test` | **111/111 pass** (169.08s) |
| Django checks | `manage.py check` | no issues |
| Migration drift | `makemigrations --check` | no changes |
| Frontend types | `npm run typecheck` | pass |
| Frontend lint | `npm run lint` | no warnings/errors |
| Frontend build | `npm run build` | success; build log `39/39` pages generated (38 route entries incl. `_not-found` and `/projects/[slug]`) |

## E2E journey (live HTTP + service layer)

Script: `/tmp/opencode/audit/e2e_audit.py` → `results.json` (55 checks: 44 pass, 11 flagged).
Of the 11 flags: **1 real failure**, 6 stale-API-response assertions, 4 string-format comparison artifacts.

| Area | Result | Evidence |
|---|---|---|
| Plan activation guard: no approvals → blocked | PASS | service raises; trigger also blocks ORM |
| ADMIN cannot grant FINANCIAL approval | PASS | `approval.financial` denied |
| Same user cannot grant both approvals | PASS | validation error |
| Activation with legal=ADMIN + financial=ACCOUNTS + activator=OWNER | PASS | status `ACTIVE`, `PLAN_ACTIVATED` audited |
| Customer register / login / `/me` | PASS | token + CUSTOMER profile |
| 8 projects + project detail | PASS | 200 |
| Public plan excerpt | PASS | cooling 1, payout 24, 100% |
| Calculator | PASS | ₹1,00,000 → 24 × (₹4,166.67 × 23 + ₹4,166.59) = ₹1,00,000.00; 2026-02-01 → 2028-01-01; source `ACTIVE_PLAN` |
| Purchase application ₹1,00,000 | PASS | `SUBMITTED` |
| Admin queue + approve | PASS | `ACTIVE` |
| Payment record + SALES blocked from verify | PASS | service-only; 403 |
| Independent ACCOUNTS verify | PASS (DB) / stale response | DB `VERIFIED`; response said `RECORDED` |
| Schedule generation | PASS | 24 rows, sum `100000.00`, cooling 1 |
| Duplicate schedule blocked | PASS | 400 |
| Mark due → submit → approve → disburse | PASS (DB) / stale responses | DB: `PAID`, reference stored |
| Duplicate disburse blocked | PASS | 400 |
| Independence: OWNER cannot disburse own approval | PASS | 400 |
| Reversal request + approve (OWNER only) | PASS (DB) / stale responses | DB: `REVERSED` with reference |
| Audit events for plan/purchase/payment/cashback actions | PASS | expected actions present |
| Cross-customer isolation | PASS | other customer hidden |
| Role isolation matrix (anon/customer/agent/sales/accounts/admin/owner) | PASS | 401/403/200 as expected |
| **Cross-agent isolation** | **FAIL** | agent2 sees agent1 lead (`leaked=True`) |
| No payment gateway / bank disbursement integration | PASS | no gateway markers; manual ledger reference only |
| Direct ORM activation without approvals | PASS | DB trigger blocks |

Customer dashboard numbers match DB: purchase `100000`, active count `1`, verified `100001`, proposed cashback `100000`, paid `4166.67` (all numerically correct). Admin and owner dashboards also match DB numerically.

Additional endpoint accuracy (all PASS): admin purchases/payments/cashback/approved-purchases list counts equal DB; owner project-financials, reports monthly volume, cashback-liabilities per due date equal DB; customer transactions/documents/statements counts equal DB.

## Frontend / route audit

`dom-audit.js` → `dom-report.json`; 25 screenshots in `/tmp/opencode/audit/shots/` (`shots-report.json`).

- All routes return 200; `/does-not-exist` returns handled 404.
- No uncaught client errors **except `/customer/statements`**, which crashes to a blank page: `Objects are not valid as a React child (found: object with keys {note})`. Cause: `summary` is a JSON object from the API but typed/rendered as a string (`frontend/app/customer/statements/page.tsx`, `frontend/lib/types.ts`).
- No horizontal overflow at 1440 px or 390 px on representative routes.
- RoleGate blocks CUSTOMER from `/admin` and redirects appropriately.
- Empty state renders for `demo_customer` (no purchases).
- Mobile nav toggle works (menu links appear after click).
- Hero 3D: desktop canvas=1; mobile and `prefers-reduced-motion` canvas=0 with static fallback.
- Calculator UI shows ₹4,166.67 × 24 / ₹1,00,000; login redirects to `/customer`; contact enquiry submits with consent.
- Customer cashback UI shows `PAID`/`REVERSED` but **does not display the payment reference** (`AUD-PAY-…`) even though the API returns it.
- No receipts API (`/customer/receipts/`, `/customer/payment-receipts/` → 404).

Screenshots (paths under `/tmp/opencode/audit/shots/`):
- Public (10): `public-home`, `public-home-mobile`, `public-projects`, `public-project-detail`, `public-calculator`, `public-cashback-plan`, `public-how-it-works`, `public-about`, `public-contact`, `public-login`.
- Customer (5): `portal-customer-overview`, `-overview-mobile`, `-purchases`, `-cashback`, `-empty`.
- Admin (5): `portal-admin-overview`, `-overview-mobile`, `-purchases`, `-payments`, `-cashback`.
- Agent (2): `portal-agent-overview`, `portal-agent-leads`.
- Owner (3): `portal-owner-overview`, `portal-owner-reports`, `portal-owner-cashback`.

Note: desktop `public-home` needed one retry (90s navigation timeout on animated page) and logged a favicon 404; the PNG was captured. Images were **not visually inspected** in this session; findings rely on DOM/behavior evidence above, not visual review.

## Findings (by severity)

### HIGH
1. **Customer statements page crashes** (blank page). `summary` JSON object rendered as React child; type mismatch. Evidence: `/customer/statements` body text length 0; React error logged.
2. **UI purchase applications cannot reach a cashback schedule.** `application-form.tsx` posts no `plan`; API accepts `plan=None`; approval keeps plan `None`; `generate-schedule` then returns 400 "cashback plan must be legally activated". Proven live: apply without plan → approve → schedule 400. Only direct API/service usage (as in this audit) supplies the plan. No endpoint exists to attach a plan after approval.
3. **Cross-agent lead exposure.** `agent_leads` returns `Lead.objects.all()`; `Lead` has no agent foreign key (only `assigned_agent_label`). Agent2 sees agent1's lead; `agent_dashboard.lead_count` counts all leads. Requires schema change to fix correctly.
4. **Active cashback plan terms are mutable without new approvals or audit.** Triggers validate only that two distinct approvals exist when `status='ACTIVE'`; they do not freeze terms. Live proof on disposable DB: changed active plan `proposed_total_percentage` 100 → 150 and saved successfully (reverted to 100 after the test). Django admin exposes the same fields. Violates "financial terms immutable once approved".

### MEDIUM
5. **Mutation endpoints return stale serialized objects.** After verify/approve/disburse/reversal transitions the response shows the pre-update status while the DB is correct. Affected: admin payment verify, cashback mark-due/submit/approve/disburse (and second-actor disburse), request/approve reversal. Frontend calls `reload()` so the UI usually recovers, but the API contract is misleading for clients.
6. **`CommissionEntry` and `Referral` are editable in Django admin** (plain `ModelAdmin`), so commission amount/status can be altered without service validation or audit. Payout execution is disabled, which limits impact.
7. **Customer cashback UI omits the payment reference** after disbursement; no receipts endpoint/UI (`PurchasePaymentReceipt` model exists but is unexposed).
8. **No product surfaces for critical operators.** No HTTP endpoint for recording purchase payments, granting plan approvals/activation, or generating agreements/documents/statements; these are service-layer/back-office-only. Plan activation can only be done via code/shell; `ApprovalRecord` admin is read-only and cannot add. Cashback cannot be activated or funded through the shipped UI.
9. **Money strings are not normalized** in dashboard payloads (`100000`, `4166.67000000000`). Numerically correct; frontend formats to INR.

### LOW / INFO
10. Payment verify view admits ADMIN but service lacks `payment.verify` → ADMIN gets 400 (not 403).
11. Admin inventory/enquiries/agents/reports/audit pages are informational (Django-admin links); no in-app management.
12. Admin `Booking`, `AgentProfile`, `ReconciliationRecord`, `AccountStatement`, `PurchaseAgreement`, `PurchaseDocument` are editable (some are financial artifacts); consider read-only or service-gated.

## What works well
- Two-party approval separation enforced by both services and DB triggers; immutable `ApprovalRecord`/`AuditEvent` (update/delete blocked).
- Append-only audit coverage for sensitive service actions; deterministic Decimal cashback math and schedule invariants (24 instalments, exact sum, cooling period).
- Independent-actor rules for disbursement and reversal; role-based routing for SALES/ACCOUNTS/OWNER.
- Dashboard/report aggregates match DB numerically across customer, admin, and owner.
- Robust empty/loading/error states; 3D fallback; responsive layout; 111 automated tests green.

## Recommended fixes before production
1. Fix statements rendering/typing and add a regression test.
2. Make plan selection part of the application UI (or attach plan server-side from an active plan) and test UI→schedule end-to-end.
3. Add an agent FK to `Lead`, scope `agent_leads`/`lead_count` to the requesting agent, and test cross-agent isolation.
4. Freeze approved plan terms (service guard + DB trigger) and audit any post-approval change attempts.
5. Re-fetch mutated objects in API views; return fresh status.
6. Make commission/referral admin read-only or route edits through audited services.
7. Expose operational endpoints (record payment, plan approvals/activation, receipts) or document a supported back-office workflow.
8. Show disbursement references/receipts in the customer UI; normalize money serialization.

## Evidence index
- `/tmp/opencode/audit/e2e_audit.py` — journey + DB assertions
- `/tmp/opencode/audit/results.json` — 55 checks (44 pass / 11 flagged)
- `/tmp/opencode/audit/shot/dom-audit.js`, `/tmp/opencode/audit/dom-report.json` — route/DOM/behavior audit
- `/tmp/opencode/audit/shot/{shoot.js,home.js}`, `/tmp/opencode/audit/shots-report.json` — screenshot runs
- `/tmp/opencode/audit/shots/*.png` — 25 screenshots
- `/tmp/opencode/audit/backend.log`, `/tmp/opencode/audit/frontend.log` — server logs
- `/tmp/opencode/audit/tokens.json` — audit session tokens
