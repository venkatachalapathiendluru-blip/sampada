# OpenCode handoff prompt

You are the principal engineer continuing Sampada EstateOS.

Read README.md and every file under docs/ before changing anything. Inspect the entire repository and run frontend/backend checks. Report architecture gaps, security risks and failing tests first.

Then implement phase-by-phase:
1. Fix project setup, lint, type checks and build.
2. Implement secure authentication and backend-enforced object-level permissions.
3. Connect public enquiry form to validated, rate-limited API with contact consent.
4. Implement site visits, customer/agent profiles, lead assignment and duplicate prevention.
5. Implement transactional plot reservation/booking and tests for concurrent booking.
6. Implement customer and agent portals with protected routes.
7. Implement admin and owner dashboards, filters, exports and audit.
8. Implement immutable financial ledger, dual approvals and reconciliation only after requirements review.
9. Preserve all cashback and commission legal approval gates. Do not activate them or accept customer funds.
10. Update docs, tests and README after every phase.

Do not invent approvals, title status, survey numbers, plot availability or company credentials. Demo data must be labelled. After each phase report files changed, migrations, commands, tests, remaining risks and next step. Do not proceed if tests fail.
