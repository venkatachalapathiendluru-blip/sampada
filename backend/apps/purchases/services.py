from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.permissions import require_permission
from apps.core.audit import record_audit_event
from apps.inventory.models import PropertyAllocation

from .models import CustomerPurchase, PurchaseApplication, PurchaseDocument, PurchasePayment


def _parse_amount(amount):
    try:
        value = Decimal(str(amount))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError({"amount": "A valid decimal amount is required."})
    if value <= 0:
        raise ValidationError({"amount": "Purchase amount must be greater than zero."})
    return value.quantize(Decimal("0.01"))


def _state(application):
    return {
        "status": application.status,
        "amount": str(application.amount),
        "customer_id": application.customer_id,
        "project_id": application.project_id,
        "allocation_id": application.allocation_id,
        "plan_id": application.plan_id,
    }


def submit_application(
    *,
    actor,
    customer,
    project,
    amount,
    allocation=None,
    plan=None,
    source=PurchaseApplication.Source.WEB,
    agent=None,
    referral_code="",
    notes="",
):
    require_permission(actor, "purchase.submit")
    if actor.pk != getattr(customer, "pk", None) and getattr(actor, "role", None) == "CUSTOMER":
        raise ValidationError("A customer can only submit their own purchase application.")
    normalized_amount = _parse_amount(amount)
    if plan is None:
        raise ValidationError({"plan": "An active cashback plan must be selected."})
    if plan.status != "ACTIVE":
        raise ValidationError({"plan": "Only an active cashback plan can be selected."})
    if allocation is not None and allocation.project_id != project.pk:
        raise ValidationError({"allocation": "Allocation does not belong to the selected project."})

    with transaction.atomic():
        if allocation is not None:
            locked_allocation = PropertyAllocation.objects.select_for_update().get(pk=allocation.pk)
            if locked_allocation.status not in {
                PropertyAllocation.Status.AVAILABLE,
                PropertyAllocation.Status.RESERVED,
            }:
                raise ValidationError({"allocation": "Allocation is not available."})
            if locked_allocation.is_public and locked_allocation.cashback_plan_id and locked_allocation.cashback_plan_id != plan.pk:
                raise ValidationError({"plan": "The selected cashback plan does not apply to this plot."})
            if locked_allocation.is_public and locked_allocation.cashback_plan_id is None:
                raise ValidationError({"plan": "No approved cashback offer is attached to this plot."})
            allocation = locked_allocation
        application = PurchaseApplication.objects.create(
            customer=customer,
            project=project,
            allocation=allocation,
            plan=plan,
            amount=normalized_amount,
            status=PurchaseApplication.Status.SUBMITTED,
            source=source,
            agent=agent,
            referral_code=referral_code or "",
            notes=notes or "",
            submitted_at=timezone.now(),
        )
        record_audit_event(
            actor=actor,
            action="PURCHASE_APPLICATION_SUBMITTED",
            object_type="PurchaseApplication",
            object_id=application.public_id,
            new_state=_state(application),
        )
    return application


def review_purchase(*, actor, application):
    require_permission(actor, "purchase.review")
    with transaction.atomic():
        locked = PurchaseApplication.objects.select_for_update().get(pk=application.pk)
        if locked.status != PurchaseApplication.Status.SUBMITTED:
            raise ValidationError(
                f"Application with status {locked.status} cannot be moved to review."
            )
        previous = _state(locked)
        locked.status = PurchaseApplication.Status.UNDER_REVIEW
        locked.save(update_fields=["status", "updated_at"])
        record_audit_event(
            actor=actor,
            action="PURCHASE_UNDER_REVIEW",
            object_type="PurchaseApplication",
            object_id=locked.public_id,
            previous_state=previous,
            new_state=_state(locked),
        )
    return locked


def verify_purchase_document(*, actor, document):
    require_permission(actor, "document.verify")
    with transaction.atomic():
        locked = PurchaseDocument.objects.select_for_update().get(pk=document.pk)
        if locked.is_verified:
            raise ValidationError("Document is already verified.")
        locked.is_verified = True
        locked.save(update_fields=["is_verified", "updated_at"])
        record_audit_event(
            actor=actor,
            action="PURCHASE_DOCUMENT_VERIFIED",
            object_type="PurchaseDocument",
            object_id=locked.pk,
            new_state={"is_verified": True, "document_type": locked.document_type},
        )
    return locked


def approve_purchase(*, actor, application, approved_amount=None):
    require_permission(actor, "purchase.approve")
    with transaction.atomic():
        locked = PurchaseApplication.objects.select_for_update().get(pk=application.pk)
        if locked.status == PurchaseApplication.Status.APPROVED:
            raise ValidationError("Purchase application is already approved.")
        if locked.status not in {
            PurchaseApplication.Status.SUBMITTED,
            PurchaseApplication.Status.UNDER_REVIEW,
        }:
            raise ValidationError(f"Application with status {locked.status} cannot be approved.")
        if CustomerPurchase.objects.filter(application=locked).exists():
            raise ValidationError("A purchase already exists for this application.")
        if locked.plan is None:
            raise ValidationError({"plan": "This application has no cashback plan and cannot be approved."})
        if locked.plan.status != "ACTIVE":
            raise ValidationError(
                {"plan": "The selected cashback plan is not active. Select an active plan before approval."}
            )

        amount = _parse_amount(approved_amount if approved_amount is not None else locked.amount)
        if locked.allocation_id:
            allocation = PropertyAllocation.objects.select_for_update().get(pk=locked.allocation_id)
            if allocation.status not in {
                PropertyAllocation.Status.AVAILABLE,
                PropertyAllocation.Status.RESERVED,
            }:
                raise ValidationError({"allocation": "Allocation is no longer available."})
            if allocation.is_public and allocation.cashback_plan_id != locked.plan_id:
                raise ValidationError({"plan": "The active cashback plan is not approved for this plot."})
            allocation.status = PropertyAllocation.Status.BOOKED
            allocation.save(update_fields=["status", "updated_at"])

        cooling = locked.plan.cooling_period_months
        instalments = locked.plan.payout_months

        previous = _state(locked)
        locked.status = PurchaseApplication.Status.APPROVED
        locked.reviewer = actor
        locked.reviewed_at = timezone.now()
        locked.save(update_fields=["status", "reviewer", "reviewed_at", "updated_at"])

        purchase = CustomerPurchase.objects.create(
            application=locked,
            customer=locked.customer,
            project=locked.project,
            allocation=locked.allocation,
            plan=locked.plan,
            purchase_amount=amount,
            cooling_period_months=cooling,
            instalment_count=instalments,
            status=CustomerPurchase.Status.ACTIVE,
            approved_by=actor,
            approved_at=timezone.now(),
            is_demo=locked.is_demo,
        )
        record_audit_event(
            actor=actor,
            action="PURCHASE_APPROVED",
            object_type="PurchaseApplication",
            object_id=locked.public_id,
            previous_state=previous,
            new_state=_state(locked),
            reference=str(purchase.public_id),
        )
    return purchase


def reject_purchase(*, actor, application, reason):
    require_permission(actor, "purchase.reject")
    normalized_reason = (reason or "").strip()
    if not normalized_reason:
        raise ValidationError({"reason": "A rejection reason is required."})
    with transaction.atomic():
        locked = PurchaseApplication.objects.select_for_update().get(pk=application.pk)
        if locked.status in {
            PurchaseApplication.Status.APPROVED,
            PurchaseApplication.Status.CANCELLED,
        }:
            raise ValidationError(f"Application with status {locked.status} cannot be rejected.")
        previous = _state(locked)
        locked.status = PurchaseApplication.Status.REJECTED
        locked.reviewer = actor
        locked.reviewed_at = timezone.now()
        locked.rejection_reason = normalized_reason
        locked.save(
            update_fields=["status", "reviewer", "reviewed_at", "rejection_reason", "updated_at"]
        )
        record_audit_event(
            actor=actor,
            action="PURCHASE_REJECTED",
            object_type="PurchaseApplication",
            object_id=locked.public_id,
            previous_state=previous,
            new_state=_state(locked),
            reason=normalized_reason,
        )
    return locked


VERIFIABLE_PAYMENT_STATUSES = {
    PurchasePayment.Status.RECORDED,
    PurchasePayment.Status.PENDING_VERIFICATION,
}


def _payment_state(payment):
    return {
        "status": payment.status,
        "amount": str(payment.amount),
        "reference": payment.reference,
        "submitted_by_id": payment.submitted_by_id,
        "verified_by_id": payment.verified_by_id,
        "reversal_of_id": payment.reversal_of_id,
    }


def record_purchase_payment(*, actor, purchase, amount, reference="", payment_mode="", currency="INR"):
    require_permission(actor, "payment.record")
    normalized_amount = _parse_amount(amount)
    with transaction.atomic():
        locked_purchase = CustomerPurchase.objects.get(pk=purchase.pk)
        if locked_purchase.status != CustomerPurchase.Status.ACTIVE:
            raise ValidationError("Payments can only be recorded against an active purchase.")
        payment = PurchasePayment.objects.create(
            purchase=locked_purchase,
            amount=normalized_amount,
            currency=(currency or "INR").upper(),
            payment_mode=payment_mode or "",
            reference=reference or "",
            status=PurchasePayment.Status.RECORDED,
            submitted_by=actor,
        )
        record_audit_event(
            actor=actor,
            action="PURCHASE_PAYMENT_RECORDED",
            object_type="PurchasePayment",
            object_id=payment.public_id,
            new_state=_payment_state(payment),
        )
    return payment


def verify_purchase_payment(*, actor, payment):
    require_permission(actor, "payment.verify")
    with transaction.atomic():
        locked = PurchasePayment.objects.select_for_update().get(pk=payment.pk)
        if locked.submitted_by_id == actor.pk:
            raise ValidationError("A payment cannot be verified by its submitter.")
        if locked.status not in VERIFIABLE_PAYMENT_STATUSES:
            raise ValidationError(f"Payment with status {locked.status} cannot be verified.")
        previous = _payment_state(locked)
        updated = PurchasePayment.objects.filter(
            pk=locked.pk, status__in=VERIFIABLE_PAYMENT_STATUSES
        ).exclude(submitted_by=actor).update(
            status=PurchasePayment.Status.VERIFIED,
            verified_by=actor,
            verified_at=timezone.now(),
            updated_at=timezone.now(),
        )
        if updated != 1:
            raise ValidationError("Payment could not be verified due to a concurrent update.")
        locked.refresh_from_db()
        record_audit_event(
            actor=actor,
            action="PURCHASE_PAYMENT_VERIFIED",
            object_type="PurchasePayment",
            object_id=locked.public_id,
            previous_state=previous,
            new_state=_payment_state(locked),
        )
    return locked


def reject_purchase_payment(*, actor, payment, reason):
    require_permission(actor, "payment.reject")
    normalized = (reason or "").strip()
    if not normalized:
        raise ValidationError({"reason": "A rejection reason is required."})
    with transaction.atomic():
        locked = PurchasePayment.objects.select_for_update().get(pk=payment.pk)
        if locked.status not in VERIFIABLE_PAYMENT_STATUSES:
            raise ValidationError(f"Payment with status {locked.status} cannot be rejected.")
        previous = _payment_state(locked)
        locked.status = PurchasePayment.Status.REJECTED
        locked.rejection_reason = normalized
        locked.save(update_fields=["status", "rejection_reason", "updated_at"])
        record_audit_event(
            actor=actor,
            action="PURCHASE_PAYMENT_REJECTED",
            object_type="PurchasePayment",
            object_id=locked.public_id,
            previous_state=previous,
            new_state=_payment_state(locked),
            reason=normalized,
        )
    return locked


def request_purchase_payment_reversal(*, actor, payment, reason):
    require_permission(actor, "payment.reversal.request")
    normalized = (reason or "").strip()
    if not normalized:
        raise ValidationError({"reason": "A reversal reason is required."})
    with transaction.atomic():
        locked = PurchasePayment.objects.select_for_update().get(pk=payment.pk)
        if locked.status != PurchasePayment.Status.VERIFIED:
            raise ValidationError("Only verified payments can have a reversal requested.")
        previous = _payment_state(locked)
        locked.status = PurchasePayment.Status.REVERSAL_REQUESTED
        locked.reversal_reason = normalized
        locked.reversal_requested_at = timezone.now()
        locked.save(
            update_fields=["status", "reversal_reason", "reversal_requested_at", "updated_at"]
        )
        record_audit_event(
            actor=actor,
            action="PURCHASE_PAYMENT_REVERSAL_REQUESTED",
            object_type="PurchasePayment",
            object_id=locked.public_id,
            previous_state=previous,
            new_state=_payment_state(locked),
            reason=normalized,
        )
    return locked


def approve_purchase_payment_reversal(*, actor, payment):
    require_permission(actor, "payment.reversal.approve")
    with transaction.atomic():
        locked = PurchasePayment.objects.select_for_update().get(pk=payment.pk)
        if locked.status != PurchasePayment.Status.REVERSAL_REQUESTED:
            raise ValidationError("Only a pending reversal request can be reversed.")
        if actor.pk in {locked.submitted_by_id, locked.verified_by_id}:
            raise ValidationError("The reversal approver must be independent of the submitter and verifier.")
        previous = _payment_state(locked)
        now = timezone.now()
        locked.status = PurchasePayment.Status.REVERSED
        locked.reversed_at = now
        locked.reversal_approved_by = actor
        locked.save(update_fields=["status", "reversed_at", "reversal_approved_by", "updated_at"])
        reversal = PurchasePayment.objects.create(
            purchase=locked.purchase,
            amount=-locked.amount,
            currency=locked.currency,
            reference=f"REVERSAL-{locked.public_id}",
            status=PurchasePayment.Status.REVERSED,
            submitted_by=actor,
            reversal_of=locked,
            reversal_reason=locked.reversal_reason,
            reversed_at=now,
            reversal_approved_by=actor,
        )
        record_audit_event(
            actor=actor,
            action="PURCHASE_PAYMENT_REVERSAL_CREATED",
            object_type="PurchasePayment",
            object_id=reversal.public_id,
            new_state=_payment_state(reversal),
            reason=locked.reversal_reason,
        )
        record_audit_event(
            actor=actor,
            action="PURCHASE_PAYMENT_REVERSED",
            object_type="PurchasePayment",
            object_id=locked.public_id,
            previous_state=previous,
            new_state=_payment_state(locked),
            reason=locked.reversal_reason,
            reference=str(reversal.public_id),
        )
    return reversal
