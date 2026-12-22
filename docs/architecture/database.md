# Data model

User; CustomerProfile; AgentProfile; Project; Plot; ProjectDocument; Lead; SiteVisit; Booking; SaleAgreement; PaymentRecord; RegistrationRecord; CommissionPolicy; CommissionEntry; CashbackPlan; CashbackSchedule; CashbackTransaction; SupportTicket; AuditEvent.

Use UUID identifiers where appropriate, Decimal/NUMERIC for money, explicit INR currency, foreign keys, indexes and timestamps. Never use floating point for authoritative money calculations. Financial records require creator, verifier/approver and audit history. Use reversal entries for corrections.

Plot statuses: AVAILABLE, RESERVED, BOOKED, AGREEMENT, REGISTERED, SOLD, BLOCKED.

## Phase 1 integrity controls

- `AuditEvent` is append-only. SQLite/PostgreSQL triggers reject `UPDATE` and `DELETE`.
- `ApprovalRecord` is append-only. It stores the structured legal/financial approval
  (type, approver, timestamp, reference, notes, creator, target plan/policy).
  Database checks reject blank/untrimmed references, self-approval, duplicate approval
  types and the same approver supplying both approvals.
- `CashbackPlan` / `CommissionPolicy` cannot be `ACTIVE` without exactly one legal and
  one financial approval from two different non-creator users. Enforced by service checks
  plus `BEFORE INSERT/UPDATE` triggers, so bulk `.update(...)` and admin edits are blocked.
- `PaymentRecord` inserts are restricted to `RECORDED` (or a `REVERSED` child row with a
  parent reversal reference). Status transitions and required workflow metadata are
  enforced by triggers. Verified rows reject changes to amount, currency, booking,
  reference, payment mode, creator, verifier and reversal link, and reject deletes.
- Reversal is a separate negative `REVERSED` row linked through `reversal_of`; the
  original record keeps its amount and is marked `REVERSED` with approver/timestamp.
- SQLite and PostgreSQL have equivalent trigger implementations. Other vendors cause the
  trigger migrations to skip silently, so such databases must not be used for financial
  data until equivalent enforcement is added.

Legacy data (existing `VERIFIED` payments, free-text approval references, draft plans) is
preserved by additive migrations. Legacy free-text approval fields are not proof of
approval and do not satisfy activation.

## Ownership and cashback model (implemented)

New/extended tables added with additive migrations:

- `accounts.CustomerProfile` — one-to-one customer metadata.
- `projects.Project` — added `short_description`, `property_type`, `hero_image_url`,
  `documents_status`, `display_order`, `is_demo`; plus `ProjectLocation` (optional,
  verified coordinates only) and `ProjectDocument`.
- `inventory.PropertyAllocation` and `inventory.AllocationReservation` — allocation status
  (available/held/booked/released) and holds.
- `crm.Enquiry`, `crm.LeadAssignment`, `crm.CustomerFollowUp` — consent-gated enquiries.
- `crm.Lead.agent` — nullable agent owner (`SET_NULL`). Agent lead/dashboard queries are
  scoped to this owner; SALES/ADMIN/OWNER retain the full queue.
- `partners.Referral`, `partners.CommissionEntry` — referral tracking; payouts disabled.
- `purchases.PurchaseApplication`, `CustomerPurchase`, `PurchaseAgreement`,
  `PurchaseDocument`, `PurchasePayment`, `PurchasePaymentReceipt` — the purchase workflow.
  `PurchasePayment` is intentionally separate from the Phase 1 `transactions.PaymentRecord`
  to avoid touching the guarded legacy payment triggers.
- `cashback.CashbackSchedule` (one per purchase), `CashbackInstalment`,
  `CashbackApproval`, `CashbackDisbursement` — the 24-instalment lifecycle.
- `reporting.AccountStatement`, `reporting.ReconciliationRecord` — statements and
  reconciliation.

Cashback plan versioning and immutability:

- `CashbackPlan` has a UUID `family_id`, monotonically increasing `version`, and a
  `supersedes` link to the previous version. `(family_id, version)` is unique.
- Financial terms (`duration_months`, `cooling_period_months`, `payout_months`,
  `proposed_total_percentage`) freeze after the first approval. Model/QuerySet save,
  update and bulk-update guards plus SQLite/PostgreSQL triggers reject changes; deletes are
  also blocked once approved. A changed term requires a new version
  (`compliance.services.create_cashback_plan_version`, permission `plan.version`).
- Migration `compliance/0006_cashbackplan_versioning_and_term_freeze.py` reinstalls the
  Phase 1 activation triggers before and after the schema change.

Cashback schedule invariants: 24 instalments, month 1 is a cooling period, the first
instalment falls one month after start, and the final instalment absorbs rounding so the
instalments sum exactly to the plan total. Schedule generation requires an `ACTIVE` plan
(which itself requires Phase 1 legal + financial approvals) and verified purchase payments
covering the purchase amount. Each schedule row snapshots `plan_version` and
`plan_percentage`, so later plan versions cannot rewrite history.

`PurchasePaymentReceipt` files are owner-scoped through their payment record. Reconciliation
records store `MATCHED`/`DISCREPANCY`, reviewer and structured detail; document verification
is restricted to DOCUMENTS/ADMIN/OWNER through `document.verify`.

> Note: adding columns to `compliance.CashbackPlan` caused SQLite to rebuild the table and
> drop the Phase 1 triggers. Migration `compliance/0005_reinstall_activation_triggers.py`
> reinstalls them, and `compliance/0006_cashbackplan_versioning_and_term_freeze.py`
> reinstalls activation plus term-freeze/no-delete triggers before and after its rebuild.
> Avoid altering guarded tables in place; verify trigger presence after any such migration.

