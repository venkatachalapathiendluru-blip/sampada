from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.core.audit import record_audit_event
from apps.inventory.models import AllocationReservation, PropertyAllocation


class Command(BaseCommand):
    help = "Expire reservation holds and safely return eligible inventory to AVAILABLE."

    def handle(self, *args, **options):
        now = timezone.now()
        count = 0
        with transaction.atomic():
            reservations = AllocationReservation.objects.select_for_update().select_related("allocation").filter(
                status=AllocationReservation.Status.HELD, expires_at__lte=now
            )
            for reservation in reservations:
                allocation = PropertyAllocation.objects.select_for_update().get(pk=reservation.allocation_id)
                reservation.status = AllocationReservation.Status.EXPIRED
                reservation.save(update_fields=["status", "updated_at"])
                if not allocation.purchases.filter(status="ACTIVE").exists() and allocation.status == PropertyAllocation.Status.RESERVED:
                    allocation.status = PropertyAllocation.Status.AVAILABLE
                    allocation.save(update_fields=["status", "updated_at"])
                record_audit_event(
                    actor=None, action="RESERVATION_EXPIRED", object_type="AllocationReservation",
                    object_id=reservation.pk, new_state={"allocation_id": allocation.pk, "status": reservation.status},
                )
                count += 1
        self.stdout.write(self.style.SUCCESS(f"Expired {count} reservation(s)."))
