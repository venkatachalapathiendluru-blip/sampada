# Backup and restore

Use provider-native encrypted, automated PostgreSQL backups with point-in-time recovery where available. Back up private media storage with versioning and a separate retention policy. Legal, identity and financial files must remain private during both backup and restore.

## Verification cadence

At least monthly, restore the latest database backup into an isolated environment, run migrations, verify counts for users, projects, allocations, purchases and cashback schedules, and run the production smoke test. Verify that media object keys resolve only through authorized download endpoints.

## PostgreSQL example

```bash
pg_dump --format=custom --no-owner "$DATABASE_URL" > edr-$(date +%F).dump
createdb edr_restore_check
pg_restore --clean --if-exists --no-owner --dbname="$RESTORE_DATABASE_URL" edr-YYYY-MM-DD.dump
```

Never restore over the live database without an approved incident/recovery decision. Store backups outside the application host, encrypt them, restrict access, and record the restore result.

## Media

Enable bucket versioning, encryption and lifecycle retention. Restore a small representative sample into an isolated bucket and test customer/admin authorization rather than making the bucket public.
