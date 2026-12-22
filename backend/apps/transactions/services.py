from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.permissions import require_permission
from apps.core.audit import record_audit_event

from .models import PaymentRecord

VERIFIABLE_STATUSES = {
    PaymentRecord.Status.RECORDED,
    PaymentRecord.Status.PENDING_VERIFICATION,
}


def _parse_amount(amount):
    try:
        value = Decimal(str(amount))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError({"amount": "A valid decimal amount is required."})
    if value <= 0:
        raise ValidationError({"amount": "Payment amount must be greater than zero."})
    return value


def _state(payment):
    return {
        "status": payment.status,
        "amount": str(payment.amount),
        "currency": payment.currency,
        "reference": payment.reference,
        "created_by_id": payment.created_by_id,
        "verified_by_id": payment.verified_by_id,
        "reversal_of_id": payment.reversal_of_id,
    }


def _require_reason(reason):
    normalized = (reason or "").strip()
    if not normalized:
        raise ValidationError({"reason": "A reason is required for this operation."})
    return normalized


def _locked_payment(payment):
    return PaymentRecord.objects.select_for_update().get(pk=payment.pk)


def _conditional_transition(*, payment, from_statuses, to_status, extra_fields=None, require_not_actor=None):
    now = timezone.now()
    fields = {"status": to_status, "updated_at": now}
    if extra_fields:
        fields.update(extra_fields)
    queryset = PaymentRecord.objects.filter(pk=payment.pk, status__in=from_statuses)
    if require_not_actor is not None:
        queryset = queryset.exclude(created_by=require_not_actor)
    updated = queryset.update(**fields)
    if updated != 1:
        current = PaymentRecord.objects.only("status").get(pk=payment.pk)
        raise ValidationError(
            f"Payment with status {current.status} cannot transition to {to_status}."
        )
    payment.refresh_from_db()
    return payment


def record_payment(*, actor, booking, amount, currency="INR", payment_mode="", reference=""):
    require_permission(actor, "payment.record")
    normalized_amount = _parse_amount(amount)
    with transaction.atomic():
        payment = PaymentRecord.objects.create(
            booking=booking,
            amount=normalized_amount,
            currency=(currency or "INR").upper(),
            payment_mode=payment_mode or "",
            reference=reference or "",
            status=PaymentRecord.Status.RECORDED,
            created_by=actor,
        )
        record_audit_event(
            actor=actor,
            action="PAYMENT_RECORDED",
            object_type="PaymentRecord",
            object_id=payment.pk,
            new_state=_state(payment),
        )
    return payment


def verify_payment(*, actor, payment):
    require_permission(actor, "payment.verify")
    with transaction.atomic():
        locked = _locked_payment(payment)
        if locked.created_by_id == actor.pk:
            raise ValidationError("A payment cannot be verified by its creator.")
        if locked.status not in VERIFIABLE_STATUSES:
            raise ValidationError(f"Payment with status {locked.status} cannot be verified.")
        previous = _state(locked)
        now = timezone.now()
        _conditional_transition(
            payment=locked,
            from_statuses=VERIFIABLE_STATUSES,
            to_status=PaymentRecord.Status.VERIFIED,
            extra_fields={
                "verified_by": actor,
                "verified_at": now,
            },
            require_not_actor=actor,
        )
        record_audit_event(
            actor=actor,
            action="PAYMENT_VERIFIED",
            object_type="PaymentRecord",
            object_id=locked.pk,
            previous_state=previous,
            new_state=_state(locked),
        )
    return locked


def reject_payment(*, actor, payment, reason):
    require_permission(actor, "payment.reject")
    normalized_reason = _require_reason(reason)
    with transaction.atomic():
        locked = _locked_payment(payment)
        if locked.status not in VERIFIABLE_STATUSES:
            raise ValidationError(f"Payment with status {locked.status} cannot be rejected.")
        previous = _state(locked)
        _conditional_transition(
            payment=locked,
            from_statuses=VERIFIABLE_STATUSES,
            to_status=PaymentRecord.Status.REJECTED,
            extra_fields={"reversal_reason": normalized_reason},
        )
        record_audit_event(
            actor=actor,
            action="PAYMENT_REJECTED",
            object_type="PaymentRecord",
            object_id=locked.pk,
            previous_state=previous,
            new_state=_state(locked),
            reason=normalized_reason,
        )
    return locked


def request_reversal(*, actor, payment, reason):
    require_permission(actor, "payment.reversal.request")
    normalized_reason = _require_reason(reason)
    with transaction.atomic():
        locked = _locked_payment(payment)
        if locked.status != PaymentRecord.Status.VERIFIED:
            raise ValidationError("Only VERIFIED payments can have a reversal requested.")
        previous = _state(locked)
        _conditional_transition(
            payment=locked,
            from_statuses={PaymentRecord.Status.VERIFIED},
            to_status=PaymentRecord.Status.REVERSAL_REQUESTED,
            extra_fields={
                "reversal_reason": normalized_reason,
                "reversal_requested_at": timezone.now(),
            },
        )
        record_audit_event(
            actor=actor,
            action="PAYMENT_REVERSAL_REQUESTED",
            object_type="PaymentRecord",
            object_id=locked.pk,
            previous_state=previous,
            new_state=_state(locked),
            reason=normalized_reason,
        )
    return locked


def approve_reversal(*, actor, payment):
    require_permission(actor, "payment.reversal.approve")
    now = timezone.now()
    with transaction.atomic():
        locked = _locked_payment(payment)
        if locked.status != PaymentRecord.Status.REVERSAL_REQUESTED:
            raise ValidationError("Only payments with a pending reversal request can be reversed.")
        if actor.pk in {locked.created_by_id, locked.verified_by_id}:
            raise ValidationError("The reversal approver must be independent of the creator and verifier.")
        previous = _state(locked)
        _conditional_transition(
            payment=locked,
            from_statuses={PaymentRecord.Status.REVERSAL_REQUESTED},
            to_status=PaymentRecord.Status.REVERSED,
            extra_fields={
                "reversed_at": now,
                "reversal_approved_by": actor,
            },
        )
        reversal = PaymentRecord.objects.create(
            booking=locked.booking,
            amount=-locked.amount,
            currency=locked.currency,
            payment_mode="",
            reference=f"REVERSAL-{locked.pk}",
            status=PaymentRecord.Status.REVERSED,
            created_by=actor,
            reversal_of=locked,
            reversal_reason=locked.reversal_reason,
            reversed_at=now,
            reversal_approved_by=actor,
        )
        record_audit_event(
            actor=actor,
            action="PAYMENT_REVERSAL_RECORD_CREATED",
            object_type="PaymentRecord",
            object_id=reversal.pk,
            new_state=_state(reversal),
            reason=locked.reversal_reason,
        )
        record_audit_event(
            actor=actor,
            action="PAYMENT_REVERSED",
            object_type="PaymentRecord",
            object_id=locked.pk,
            previous_state=previous,
            new_state=_state(locked),
            reason=locked.reversal_reason,
            reference=str(reversal.pk),
        )
    return reversal
