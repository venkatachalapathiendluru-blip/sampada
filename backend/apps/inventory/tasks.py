import logging

from celery import shared_task
from django.core import management


logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 5},
    acks_late=True,
)
def expire_reservations_task(self):
    # The command locks each held reservation and only processes expired rows,
    # so retries are idempotent and cannot create duplicate financial records.
    management.call_command("expire_reservations", verbosity=0)
    logger.info("reservation_expiry_completed task_id=%s", self.request.id)
    return {"status": "completed"}
