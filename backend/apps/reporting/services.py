from django.core.exceptions import ValidationError
from django.db import transaction

from apps.accounts.permissions import require_permission
from apps.core.audit import record_audit_event

from .models import ReconciliationRecord


def reconcile_record(*, actor, record, status, notes=""):
    require_permission(actor, "report.reconcile")
    if status not in {
        ReconciliationRecord.Status.MATCHED,
        ReconciliationRecord.Status.DISCREPANCY,
    }:
        raise ValidationError("Reconciliation status must be MATCHED or DISCREPANCY.")
    with transaction.atomic():
        locked = ReconciliationRecord.objects.select_for_update().get(pk=record.pk)
        previous = {"status": locked.status, "notes": locked.notes}
        locked.status = status
        locked.notes = (notes or locked.notes or "").strip()
        locked.save(update_fields=["status", "notes", "updated_at"])
        record_audit_event(
            actor=actor,
            action="RECONCILIATION_UPDATED",
            object_type="ReconciliationRecord",
            object_id=locked.pk,
            previous_state=previous,
            new_state={"status": locked.status, "notes": locked.notes},
        )
    return locked
