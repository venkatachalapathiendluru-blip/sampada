from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.core.audit import record_audit_event

from .models import CommissionEntry, Partnership, PartnershipInventory


def partnership_is_authorized(partnership):
    today = timezone.localdate()
    return (
        partnership.status == Partnership.Status.ACTIVE
        and partnership.developer.verification_status == partnership.developer.VerificationStatus.VERIFIED
        and partnership.marketing_authorized
        and (partnership.expiry_date is None or partnership.expiry_date >= today)
    )


@transaction.atomic
def authorize_inventory(*, actor, partnership, allocation):
    if not partnership_is_authorized(partnership):
        raise ValidationError("Only an active, verified and unexpired partnership can receive inventory.")
    if not partnership.inventory_authorized:
        raise ValidationError("This partnership does not have inventory authorization.")
    if allocation.project_id not in partnership.project_links.values_list("project_id", flat=True):
        raise ValidationError("The partnership is not linked to this project.")
    if hasattr(allocation, "partnership_allocation"):
        raise ValidationError("This plot is already allocated to a partnership.")
    link = PartnershipInventory.objects.create(
        partnership=partnership, allocation=allocation, authorized_at=timezone.now()
    )
    record_audit_event(
        actor=actor, action="PARTNERSHIP_INVENTORY_AUTHORIZED",
        object_type="PartnershipInventory", object_id=link.pk,
        new_state={"partnership_id": partnership.pk, "allocation_id": allocation.pk},
    )
    return link


@transaction.atomic
def create_commission_for_purchase(*, actor, purchase, partnership, agent_profile, rate, basis="PURCHASE_AMOUNT"):
    if purchase.allocation_id is None:
        raise ValidationError("A commission requires a specific purchased allocation.")
    if not partnership_is_authorized(partnership):
        raise ValidationError("Commission requires an active authorized partnership.")
    if not PartnershipInventory.objects.filter(partnership=partnership, allocation=purchase.allocation).exists():
        raise ValidationError("The purchased plot was not authorized under this partnership.")
    if CommissionEntry.objects.filter(purchase=purchase, partnership=partnership).exists():
        raise ValidationError("A commission already exists for this purchase and partnership.")
    base = purchase.purchase_amount
    amount = (base * Decimal(str(rate)) / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    entry = CommissionEntry.objects.create(
        agent_profile=agent_profile, purchase=purchase, partnership=partnership,
        project=purchase.project, allocation=purchase.allocation,
        calculation_basis=basis, commission_rate=rate, base_amount=base,
        amount=amount, status=CommissionEntry.Status.EARNED, earned_at=timezone.now(),
    )
    record_audit_event(
        actor=actor, action="COMMISSION_EARNED", object_type="CommissionEntry",
        object_id=entry.pk, new_state={"purchase_id": str(purchase.public_id), "amount": str(amount)},
    )
    return entry


@transaction.atomic
def reverse_commission(*, actor, entry, reason):
    if entry.status in {CommissionEntry.Status.PAID, CommissionEntry.Status.REVERSED}:
        raise ValidationError("A paid or already reversed commission cannot be reversed here.")
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError({"reason": "A reversal reason is required."})
    entry.status = CommissionEntry.Status.REVERSED
    entry.reversal_reason = reason
    entry.save(update_fields=["status", "reversal_reason", "updated_at"])
    record_audit_event(actor=actor, action="COMMISSION_REVERSED", object_type="CommissionEntry", object_id=entry.pk, reason=reason)
    return entry
