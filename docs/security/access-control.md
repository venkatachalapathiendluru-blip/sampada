# Roles and permissions

PUBLIC: published project information and enquiry.
CUSTOMER: own profile, enquiries, bookings, documents, receipts and support.
AGENT: own profile and permitted leads/customer follow-up.
SALES: leads, visits and booking requests.
ACCOUNTS: payment records, verification, reconciliation and authorised refunds.
DOCUMENTS: document upload and verification.
ADMIN: operational management within scope.
OWNER: business-wide reporting and approvals.
SUPER_ADMIN: technical configuration.

Enforce permissions in Django, including object-level filtering. No user may approve their own financial transaction. Privileged production accounts should use MFA.

## Phase 1 enforced permission map

Authorization is implemented in `backend/apps/accounts/permissions.py` and enforced in
services, not only in the UI. Unknown roles or unknown permission names fail closed.

| Permission | Roles |
| --- | --- |
| `payment.record` | SALES, ACCOUNTS, OWNER, ADMIN |
| `payment.verify` | ACCOUNTS, OWNER |
| `payment.reject` | ACCOUNTS, OWNER |
| `payment.reversal.request` | ACCOUNTS, OWNER |
| `payment.reversal.approve` | OWNER |
| `approval.legal` | ADMIN, OWNER |
| `approval.financial` | ACCOUNTS, OWNER |
| `plan.activate` / `plan.deactivate` | ADMIN, OWNER |
| `plan.version` | ADMIN, OWNER |

Rules that are enforced by services and by database constraints/triggers:

- A payment cannot be verified by its creator; legal/financial approvals cannot be
  granted by the record creator.
- Legal and financial approvals must come from two different users.
- Payment transitions are `RECORDED|PENDING_VERIFICATION -> VERIFIED|REJECTED`,
  `VERIFIED -> REVERSAL_REQUESTED -> REVERSED`; no other transitions are accepted.
- Reversals create a separate negative `REVERSED` record and never mutate the original
  amount, reference, verifier or timing fields.
- Every transition/allocation writes an append-only `AuditEvent` with actor and states.
- Superusers bypass the role lookup but every privileged action is still audited.

Legacy free-text `legal_approval_reference` / `financial_approval_reference` fields are
retained for history only and are not accepted as approval proof.

## Ownership and cashback permissions (implemented)

Added to the same fail-closed map in `backend/apps/accounts/permissions.py`.

| Permission | Roles |
| --- | --- |
| `purchase.submit` | CUSTOMER, AGENT, SALES, ADMIN, OWNER |
| `purchase.review` | ADMIN, SALES, OWNER |
| `purchase.approve` | ADMIN, OWNER |
| `purchase.reject` | ADMIN, OWNER |
| `cashback.generate` | ADMIN, OWNER, ACCOUNTS |
| `cashback.manage` | ADMIN, ACCOUNTS, OWNER |
| `cashback.approve` | ADMIN, OWNER |
| `cashback.disburse` | ACCOUNTS, OWNER |
| `cashback.reverse` | OWNER |
| `agent.lead.create` | AGENT, SALES, ADMIN, OWNER |
| `agent.lead.view` | AGENT, SALES, ADMIN, OWNER |
| `agent.lead.assign` | SALES, ADMIN, OWNER |
| `report.view` | ADMIN, OWNER |
| `report.reconcile` | ACCOUNTS, ADMIN, OWNER |
| `document.view` | CUSTOMER, AGENT, DOCUMENTS, SALES, ACCOUNTS, ADMIN, OWNER |
| `document.verify` | DOCUMENTS, ADMIN, OWNER |

Enforced separation rules:

- A customer can only submit an application for themselves; isolation is applied on every
  customer query.
- Approval of a purchase requires `purchase.approve`; the applicant cannot approve it.
- A cashback instalment can only be approved by a role with `cashback.approve` and
  disbursed by a different role with `cashback.disburse`. Because the two sets only overlap
  for OWNER, an OWNER approver still cannot disburse the same instalment (independent actor
  check).
- Reversals require `cashback.reverse` and follow the same independent-actor logic.
- The API view layer uses role permission classes (`IsCustomer`, `IsAgent`, `IsLeadViewer`,
  `IsPaymentRecorder`, `IsDocumentReviewer`, `IsReportingOps`, `IsAdminRole`, `IsOwnerRole`)
  and the services re-check fine-grained permissions and audit each action.
- `IsLeadViewer` allows AGENT/SALES/ADMIN/OWNER, but AGENT list/detail access is further
  restricted to leads whose `agent` is the requesting user.
- API service errors map `PermissionDenied` to **403** and validation failures to **400**;
  they no longer appear as unhandled 500s.

