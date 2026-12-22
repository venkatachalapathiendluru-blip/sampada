# Background jobs

Redis is the broker/result backend. Run one worker pool and one Beat scheduler per production deployment unless the platform provides an equivalent scheduler.

```bash
celery -A config worker --loglevel=INFO
celery -A config beat --loglevel=INFO
```

`apps.inventory.tasks.expire_reservations_task` runs every five minutes. The underlying expiry command locks rows, filters only held reservations past their expiry, and is safe to retry. It changes inventory back to available only when there is no active purchase. Do not add a second scheduler for the same task.

Monitor worker failures, retry counts, queue depth and Beat heartbeat. Investigate repeated failures before manually replaying tasks. Payment and financial tasks must use immutable references/idempotency keys before being enabled in production.
