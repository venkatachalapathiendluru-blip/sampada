# Phase 6 audit — EDR Properties

## Baseline findings

- The repository already contains separate public, customer, agent, developer,
  admin and owner surfaces, with role gates on protected layouts.
- Public project responses are filtered to reviewed/published records and use
  a deliberate empty state when no listing is available.
- Cashback plans, schedules, payments, funding and reports are approval-gated;
  public copy consistently labels the arrangement as proposed and illustrative.
- Lead assignment, activity and site-visit workflows are present and enforce
  agent ownership on the server.
- A small number of operational admin screens intentionally link to the
  secured Django admin for sensitive record creation/editing instead of
  duplicating unrestricted browser forms.

## Phase 6 corrections

- Added one shared upload policy for project images, project documents,
  developer/partnership documents and purchase/payment evidence: PDF or common
  image types, maximum 10 MB, enforced at model validation boundaries.
- Preserved existing upload paths and records; the migration only changes
  validators on existing fields.
- Updated health/API documentation service branding to EDR Properties.
- Added EDR-focused metadata, Open Graph/Twitter metadata and a deployment
  configurable site URL to the Next.js root layout.
- Renamed the browser token key to an EDR-specific key while reading the legacy
  key once for backwards compatibility, then removing it on the next token
  write or logout.

## Remaining deployment requirements

- Set `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_SITE_URL` for the deployed
  environment; do not rely on localhost defaults.
- Configure production storage for `MEDIA_ROOT` and serve uploaded files from a
  private, access-controlled media origin where required.
- Add external error monitoring, backups, job scheduling and payment-provider
  reconciliation credentials in the deployment environment.
- Browser end-to-end tests against a seeded environment remain a deployment
  responsibility; the repository currently contains unit/API coverage rather
  than a Playwright/Cypress suite.
