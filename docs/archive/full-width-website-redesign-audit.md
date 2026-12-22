# Full-Width Website Redesign Audit

## Scope
Visual/responsive redesign of the public marketing website (home, projects, calculator, how-it-works, about, contact) with preserved backend/business behavior.

## Components changed
- Layout/system: `frontend/app/globals.css`, `frontend/tailwind.config.ts`, `frontend/app/layout.tsx`
- Global shell: `frontend/components/navbar.tsx`, `frontend/components/footer.tsx`, `frontend/components/brand.tsx`
- Home: `frontend/app/page.tsx`
- Hero visual: `frontend/components/hero-visual.tsx` (replaced abstract 3D coin visual with premium property visual treatment)
- Denomination table: `frontend/components/marketing/denomination-table.tsx`
- Calculator: `frontend/components/marketing/plan-calculator.tsx`, `frontend/app/calculator/page.tsx`, `frontend/app/calculator/calculator-client.tsx` (layout only; logic preserved)
- Projects: `frontend/components/marketing/project-card.tsx`, `frontend/components/marketing/projects-grid.tsx`, `frontend/app/projects/page.tsx`
- Timeline/process: `frontend/components/marketing/plan-timeline.tsx`, `frontend/app/how-it-works/page.tsx`, `frontend/app/cashback-plan/page.tsx`
- Other marketing pages aligned to layout system: `frontend/app/about/page.tsx`, `frontend/app/contact/page.tsx`, `frontend/components/marketing/enquiry-form.tsx`

## Image assets added (local, illustrative SVG)
Stored in `frontend/public/images/`:
- `hero-estate.svg` — illustrative premium residential plotted development (landscaped roads/greenery), used in hero (16:9/4:3 responsive container).
- `project-layout-aerial.svg` — illustrative residential layout aerial view (project card visual).
- `project-plots.svg` — illustrative landscaped residential plots (project card visual).
- `project-gated-community.svg` — illustrative modern gated community entrance (project card visual).
- `project-green-development.svg` — illustrative green residential development (project card visual).

Notes:
- No text baked into images, no fake logos/approvals/survey numbers/property claims.
- Project cards use real `hero_image_url` when present; otherwise these illustrative visuals are shown with an “Illustrative visual” label.
- SVG used for crisp, lightweight, license-safe illustrative assets (no random copyrighted downloads).

## Layout widths (responsive)
- Container: `max-width: 1520px`; width `min(1520px, calc(100% - 40px))` (mobile-safe), giving ~92–94% usable width on large desktops.
- Sections: consistent vertical spacing (`96px` desktop, `72px` tablet, `56px` mobile).
- Hero: 2-column responsive grid (`minmax` columns) at desktop; stacks on mobile.
- Denomination table: full container width on desktop; mobile switches to stacked cards (no horizontal squeeze).
- Projects: 4 columns on XL desktop, 2 columns medium/tablet, 1 column mobile.
- Calculator: 2-column desktop (`xl`), stacked mobile.

## Denomination/calculation compliance
- Denomination table values are computed dynamically with existing `computePlan` (`frontend/lib/calculator.ts`); no hardcoded calculated amounts.
- Preserved logic: 1 cooling month, 24 monthly instalments, 25-month total timeline, monthly rounded to 2 decimals, final instalment adjusted so 24 instalments sum exactly to total.
- Example check (computePlan): ₹10,00,000 => monthly `₹41,666.67`, final `₹41,666.59`, total `₹10,00,000.00`.
- Calculator continues to use backend `/public/calculator/` when available; local fallback uses same `computePlan` and is labeled illustrative (not approved customer schedule).
- Illustrative-only disclaimers retained.

## Desktop results
Validated on local production build (`next build` + `next start`) with Playwright screenshots:
- 1636px: content uses full width (container ~1504px effective), no excessive side margins, hero balanced, trust strip full-width, denomination table large/readable, calculator 2-column, project cards image-led.
- 1440px: same layout integrity, no horizontal overflow.
- Horizontal overflow check (scrollWidth-clientWidth): 1636 = 0, 1440 = 0.

## Mobile results
- 390px: stacked hero, trust strip 2-column compact grid, denomination cards (no 7-column squeeze), project cards single-column, calculator stacked with readable fields/cards, mobile menu functional.
- 360px: no horizontal overflow after fixing hero overlay visibility and defensive responsive table/card rules.
- Horizontal overflow check: 390 = 0, 360 = 0.

## Tests run
Frontend (`/frontend`):
- `npm run test` — PASS (8/8)
- `npm run typecheck` — PASS
- `npm run lint` — PASS
- `npm run build` — PASS

Backend (`/backend`):
- `./backend/.venv/bin/python backend/manage.py check` — PASS (0 issues)
- `./backend/.venv/bin/python backend/manage.py test --settings=config.settings` — PASS (0 tests found, 0 failures)

## Screenshots captured
`docs/screenshots-redesign/`:
- `home-1636-full.png`, `home-1636-hero.png`, `home-1636-denominations.png`, `home-1636-calculator.png`, `home-1636-projects.png`, `home-1636-bottom.png`
- `home-1440-full.png`, `home-1440-denominations.png`, `home-1440-calculator.png`
- `home-390-full.png`, `home-390-hero.png`, `home-390-denominations.png`, `home-390-projects.png`, `home-390-calculator.png`
- `home-360-full.png`, `home-360-denominations.png`

## Preserved (not modified)
- Auth, customer/agent/admin/owner flows and permissions
- Approval/payment/cashback/audit workflows and PostgreSQL triggers/migrations
- Transaction lifecycle and backend API contracts
- No real payment integrations; no financial operations activated

## Remaining issues / notes
- Project imagery is illustrative SVG when real project photos are unavailable; real photos should replace them when provided (component already prefers `hero_image_url`).
- I did not run PostgreSQL-specific migrations/tests beyond Django check/tests in the available environment (no DB-specific command configured in repo docs beyond standard Django). 
- Playwright was used for local screenshot validation; no deploy/publish was performed.
