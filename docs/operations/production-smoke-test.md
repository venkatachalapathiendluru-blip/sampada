# Production smoke test

Run after deployment with a dedicated test account and isolated test data. Never use a real customer's identity, payment, document or phone number.

1. Open `NEXT_PUBLIC_SITE_URL` and confirm the homepage, projects and property detail routes load without console errors.
2. Register and log in with the test account; verify logout and protected-route redirects.
3. Submit one enquiry and confirm it appears only to the authorized customer/agent/admin roles.
4. Upload a harmless test document and verify it is downloadable only through an authorized endpoint; a direct object URL and another user's endpoint must fail.
5. As an agent, confirm only assigned leads are visible; as an admin, confirm project and inventory controls are available.
6. Create a test reservation, verify expiry behavior in a non-production test environment, and confirm no duplicate reservation or payment record is created on retry.
7. Confirm HTTPS redirect, secure cookies, `X-Request-ID`, health/log visibility, and the configured error-monitoring event path.
8. Remove all test records and retain the test evidence.
