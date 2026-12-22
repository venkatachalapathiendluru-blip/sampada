from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.core.audit import record_audit_event

from .models import AllocationReservation, PropertyAllocation


ALLOWED_TRANSITIONS = {
    PropertyAllocation.Status.AVAILABLE: {
        PropertyAllocation.Status.RESERVED,
        PropertyAllocation.Status.BLOCKED,
        PropertyAllocation.Status.UNDER_REVIEW,
    },
    PropertyAllocation.Status.RESERVED: {
        PropertyAllocation.Status.AVAILABLE,
        PropertyAllocation.Status.SOLD,
        PropertyAllocation.Status.BLOCKED,
    },
    PropertyAllocation.Status.UNDER_REVIEW: {
        PropertyAllocation.Status.AVAILABLE,
        PropertyAllocation.Status.BLOCKED,
    },
    PropertyAllocation.Status.BLOCKED: {PropertyAllocation.Status.AVAILABLE},
    PropertyAllocation.Status.SOLD: set(),
    PropertyAllocation.Status.BOOKED: {PropertyAllocation.Status.SOLD},
}


def _state(allocation):
    return {"status": allocation.status, "project_id": allocation.project_id, "code": allocation.code}


@transaction.atomic
def transition_allocation(*, actor, allocation, status):
    locked = PropertyAllocation.objects.select_for_update().get(pk=allocation.pk)
    if status not in PropertyAllocation.Status.values:
        raise ValidationError({"status": "Invalid inventory status."})
    if status == locked.status:
        return locked
    if status not in ALLOWED_TRANSITIONS.get(locked.status, set()):
        raise ValidationError(f"Inventory cannot move from {locked.status} to {status}.")
    previous = _state(locked)
    locked.status = status
    locked.save(update_fields=["status", "updated_at"])
    record_audit_event(
        actor=actor,
        action="INVENTORY_STATUS_CHANGED",
        object_type="PropertyAllocation",
        object_id=locked.public_id,
        previous_state=previous,
        new_state=_state(locked),
    )
    return locked


@transaction.atomic
def reserve_allocation(*, actor, allocation, customer, expires_at=None, notes=""):
    locked = PropertyAllocation.objects.select_for_update().get(pk=allocation.pk)
    if locked.status != PropertyAllocation.Status.AVAILABLE:
        raise ValidationError("Only an available plot can be reserved.")
    if expires_at is None:
        raise ValidationError({"expires_at": "A reservation expiry is required."})
    if expires_at <= timezone.now():
        raise ValidationError({"expires_at": "Reservation expiry must be in the future."})
    if AllocationReservation.objects.filter(
        allocation=locked,
        status__in=[AllocationReservation.Status.HELD, AllocationReservation.Status.CONFIRMED],
    ).exists():
        raise ValidationError("This plot already has an active reservation.")
    reservation = AllocationReservation.objects.create(
        allocation=locked, customer=customer, expires_at=expires_at, notes=notes or ""
    )
    locked.status = PropertyAllocation.Status.RESERVED
    locked.save(update_fields=["status", "updated_at"])
    record_audit_event(
        actor=actor,
        action="INVENTORY_RESERVED",
        object_type="PropertyAllocation",
        object_id=locked.public_id,
        new_state={**_state(locked), "reservation_id": reservation.pk, "customer_id": customer.pk},
    )
    return reservation
