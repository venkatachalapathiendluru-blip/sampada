# Rollback procedure

1. Stop promotion of the new frontend and keep the previous known-good release available.
2. If the issue is application-only, roll back the web, worker and Beat releases together so code and task definitions match.
3. Do not reverse database migrations automatically. Take a backup, assess data changes, and use a forward corrective migration unless an approved recovery plan says otherwise.
4. If a migration is incompatible, route traffic to the last compatible release only after confirming it can read the current schema.
5. Preserve logs, request IDs, failed job IDs and audit records for investigation.
6. Re-run the smoke test and confirm reservation, document authorization and financial approval paths before reopening traffic.
