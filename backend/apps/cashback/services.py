from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.permissions import require_permission
from apps.core.audit import record_audit_event
from apps.purchases.models import PurchasePayment

from .calculator import compute_plan
from .models import (
    CashbackApproval,
    CashbackDisbursement,
    CashbackInstalment,
    CashbackSchedule,
    CashbackFundingAllocation,
)

COOLING_REQUIRED_MESSAGE = "The cashback plan must be legally activated before a schedule is generated."
PAYMENT_REQUIRED_MESSAGE = (
    "Verified payments must cover the purchase amount before a cashback schedule is generated."
)


def _state(instalment):
    return {
        "status": instalment.status,
        "amount": str(instalment.amount),
        "number": instalment.number,
        "approved_by_id": instalment.approved_by_id,
        "paid_at": instalment.paid_at.isoformat() if instalment.paid_at else None,
    }


def _locked(schedule_id):
    return CashbackSchedule.objects.select_for_update().get(pk=schedule_id)


def _transition(instalment, from_statuses, to_status, extra_fields=None):
    fields = {"status": to_status, "updated_at": timezone.now()}
    if extra_fields:
        fields.update(extra_fields)
    updated = CashbackInstalment.objects.filter(
        pk=instalment.pk, status__in=from_statuses
    ).update(**fields)
    if updated != 1:
        current = CashbackInstalment.objects.only("status").get(pk=instalment.pk)
        raise ValidationError(
            f"Instalment with status {current.status} cannot transition to {to_status}."
        )
    instalment.refresh_from_db()
    return instalment


def generate_schedule(*, actor, purchase, start_date=None):
    require_permission(actor, "cashback.generate")
    with transaction.atomic():
        locked_purchase = purchase.__class__.objects.select_for_update().get(pk=purchase.pk)
        if locked_purchase.status != locked_purchase.Status.ACTIVE:
            raise ValidationError("Only active purchases can generate a cashback schedule.")
        existing = CashbackSchedule.objects.filter(purchase=locked_purchase).first()
        if existing is not None:
            return existing
        plan = locked_purchase.plan
        if plan is None or plan.status != "ACTIVE":
            raise ValidationError(COOLING_REQUIRED_MESSAGE)
        verified_total = (
            PurchasePayment.objects.filter(
                purchase=locked_purchase, status=PurchasePayment.Status.VERIFIED
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )
        if verified_total < locked_purchase.purchase_amount:
            raise ValidationError(PAYMENT_REQUIRED_MESSAGE)

        start = start_date or (
            locked_purchase.approved_at.date() if locked_purchase.approved_at else timezone.localdate()
        )
        computed = compute_plan(
            locked_purchase.purchase_amount,
            cooling_period_months=locked_purchase.cooling_period_months,
            instalment_count=locked_purchase.instalment_count,
            total_percentage=plan.proposed_total_percentage,
            start_date=start,
        )
        funding = CashbackFundingAllocation.objects.select_for_update().filter(
            plan=plan, status__in=[CashbackFundingAllocation.Status.FUNDED, CashbackFundingAllocation.Status.PARTIALLY_ALLOCATED, CashbackFundingAllocation.Status.RECONCILED]
        ).order_by("created_at").first()
        if funding and funding.remaining_balance < computed["total_cashback"]:
            raise ValidationError("Insufficient reconciled funding for this cashback enrolment.")
        schedule = CashbackSchedule.objects.create(
            purchase=locked_purchase,
            plan=plan,
            plan_version=plan.version,
            plan_percentage=plan.proposed_total_percentage,
            cooling_period_months=computed["cooling_period_months"],
            instalment_count=computed["instalment_count"],
            total_amount=computed["total_cashback"],
            monthly_amount=computed["monthly_amount"],
            final_instalment_amount=computed["final_instalment_amount"],
            start_date=start,
            status=CashbackSchedule.Status.ACTIVE,
            generated_at=timezone.now(),
            generated_by=actor,
            is_demo=locked_purchase.is_demo,
        )
        CashbackInstalment.objects.bulk_create(
            [
                CashbackInstalment(
                    schedule=schedule,
                    number=item["number"],
                    due_date=item["due_date"],
                    amount=item["amount"],
                    status=CashbackInstalment.Status.SCHEDULED,
                )
                for item in computed["instalments"]
            ]
        )
        if funding:
            funding.allocated_amount += computed["total_cashback"]
            funding.status = CashbackFundingAllocation.Status.PARTIALLY_ALLOCATED
            funding.save(update_fields=["allocated_amount", "status", "updated_at"])
        record_audit_event(
            actor=actor,
            action="CASHBACK_SCHEDULE_GENERATED",
            object_type="CashbackSchedule",
            object_id=schedule.public_id,
            new_state={
                "purchase_id": str(locked_purchase.public_id),
                "instalment_count": schedule.instalment_count,
                "total_amount": str(schedule.total_amount),
            },
        )
    return schedule


def mark_due(*, actor, instalment):
    require_permission(actor, "cashback.manage")
    with transaction.atomic():
        previous = _state(instalment)
        _transition(instalment, {CashbackInstalment.Status.SCHEDULED}, CashbackInstalment.Status.DUE)
        record_audit_event(
            actor=actor,
            action="CASHBACK_INSTALMENT_DUE",
            object_type="CashbackInstalment",
            object_id=instalment.pk,
            previous_state=previous,
            new_state=_state(instalment),
        )
    return instalment


def submit_for_approval(*, actor, instalment):
    require_permission(actor, "cashback.manage")
    with transaction.atomic():
        previous = _state(instalment)
        _transition(
            instalment, {CashbackInstalment.Status.DUE}, CashbackInstalment.Status.PENDING_APPROVAL
        )
        record_audit_event(
            actor=actor,
            action="CASHBACK_INSTALMENT_SUBMITTED",
            object_type="CashbackInstalment",
            object_id=instalment.pk,
            previous_state=previous,
            new_state=_state(instalment),
        )
    return instalment


def approve_instalment(*, actor, instalment, reference):
    require_permission(actor, "cashback.approve")
    normalized = (reference or "").strip()
    if not normalized:
        raise ValidationError({"reference": "An approval reference is required."})
    with transaction.atomic():
        locked = CashbackInstalment.objects.select_for_update().get(pk=instalment.pk)
        if locked.status != CashbackInstalment.Status.PENDING_APPROVAL:
            raise ValidationError("Only instalments pending approval can be approved.")
        if CashbackApproval.objects.filter(instalment=locked).exists():
            raise ValidationError("This instalment is already approved.")
        now = timezone.now()
        previous = _state(locked)
        _transition(
            locked,
            {CashbackInstalment.Status.PENDING_APPROVAL},
            CashbackInstalment.Status.APPROVED,
            {"approved_by": actor, "approved_at": now},
        )
        CashbackApproval.objects.create(
            instalment=locked, approver=actor, approved_at=now, reference=normalized
        )
        record_audit_event(
            actor=actor,
            action="CASHBACK_INSTALMENT_APPROVED",
            object_type="CashbackInstalment",
            object_id=locked.pk,
            previous_state=previous,
            new_state=_state(locked),
            reference=normalized,
        )
    return locked


def record_disbursement(*, actor, instalment, reference, mode="", amount=None):
    require_permission(actor, "cashback.disburse")
    normalized = (reference or "").strip()
    if not normalized:
        raise ValidationError({"reference": "A disbursement reference is required."})
    with transaction.atomic():
        locked = CashbackInstalment.objects.select_for_update().get(pk=instalment.pk)
        if locked.status != CashbackInstalment.Status.APPROVED:
            raise ValidationError("Only APPROVED instalments can be recorded as paid.")
        if locked.approved_by_id and locked.approved_by_id == actor.pk:
            raise ValidationError("The disbursing user must be independent of the approver.")
        if CashbackDisbursement.objects.filter(instalment=locked).exists():
            raise ValidationError("This instalment already has a recorded disbursement.")
        now = timezone.now()
        previous = _state(locked)
        _transition(
            locked,
            {CashbackInstalment.Status.APPROVED},
            CashbackInstalment.Status.PAID,
            {"paid_at": now, "payment_reference": normalized},
        )
        CashbackDisbursement.objects.create(
            instalment=locked,
            amount=locked.amount if amount is None else amount,
            reference=normalized,
            recorded_by=actor,
            recorded_at=now,
            mode=mode or "",
            evidence_reference=normalized,
            reconciliation_status="PENDING",
            is_demo=locked.schedule.is_demo,
        )
        schedule = _locked(locked.schedule_id)
        if not schedule.instalments.exclude(status=CashbackInstalment.Status.PAID).exists():
            schedule.status = CashbackSchedule.Status.COMPLETED
            schedule.save(update_fields=["status", "updated_at"])
        record_audit_event(
            actor=actor,
            action="CASHBACK_INSTALMENT_PAID",
            object_type="CashbackInstalment",
            object_id=locked.pk,
            previous_state=previous,
            new_state=_state(locked),
            reference=normalized,
        )
    return locked


@transaction.atomic
def record_funding(*, actor, plan, legal_entity, funding_source, approved_amount,
                   actual_funded_amount, evidence_reference, notes=""):
    require_permission(actor, "cashback.manage")
    if not evidence_reference or not evidence_reference.strip():
        raise ValidationError({"evidence_reference": "Funding evidence is required."})
    if actual_funded_amount < 0 or approved_amount < 0 or actual_funded_amount > approved_amount:
        raise ValidationError("Actual funding must be non-negative and cannot exceed approved funding.")
    funding = CashbackFundingAllocation.objects.create(
        plan=plan,
        legal_entity=legal_entity.strip(),
        funding_source=funding_source.strip(),
        approved_amount=approved_amount,
        actual_funded_amount=actual_funded_amount,
        funded_at=timezone.now(),
        evidence_reference=evidence_reference.strip(),
        status=CashbackFundingAllocation.Status.FUNDED,
        notes=notes,
    )
    record_audit_event(
        actor=actor, action="CASHBACK_FUNDING_RECORDED", object_type="CashbackFundingAllocation",
        object_id=funding.pk, new_state={"plan_id": plan.pk, "actual_funded_amount": str(actual_funded_amount)},
        reference=evidence_reference.strip(),
    )
    return funding


def available_funding(*, plan=None):
    qs = CashbackFundingAllocation.objects.all()
    if plan is not None:
        qs = qs.filter(plan=plan)
    totals = qs.aggregate(funded=Sum("actual_funded_amount"), allocated=Sum("allocated_amount"))
    return (totals["funded"] or 0) - (totals["allocated"] or 0)


def request_reversal(*, actor, instalment, reason):
    require_permission(actor, "cashback.reverse")
    normalized = (reason or "").strip()
    if not normalized:
        raise ValidationError({"reason": "A reversal reason is required."})
    with transaction.atomic():
        locked = CashbackInstalment.objects.select_for_update().get(pk=instalment.pk)
        if locked.status != CashbackInstalment.Status.PAID:
            raise ValidationError("Only PAID instalments can have a reversal requested.")
        previous = _state(locked)
        _transition(
            locked,
            {CashbackInstalment.Status.PAID},
            CashbackInstalment.Status.REVERSAL_REQUESTED,
            {"notes": normalized},
        )
        record_audit_event(
            actor=actor,
            action="CASHBACK_REVERSAL_REQUESTED",
            object_type="CashbackInstalment",
            object_id=locked.pk,
            previous_state=previous,
            new_state=_state(locked),
            reason=normalized,
        )
    return locked


def approve_reversal(*, actor, instalment, reason=""):
    require_permission(actor, "cashback.reverse")
    with transaction.atomic():
        locked = CashbackInstalment.objects.select_for_update().get(pk=instalment.pk)
        if locked.status != CashbackInstalment.Status.REVERSAL_REQUESTED:
            raise ValidationError("Only a pending reversal request can be reversed.")
        previous = _state(locked)
        _transition(
            locked,
            {CashbackInstalment.Status.REVERSAL_REQUESTED},
            CashbackInstalment.Status.REVERSED,
        )
        record_audit_event(
            actor=actor,
            action="CASHBACK_INSTALMENT_REVERSED",
            object_type="CashbackInstalment",
            object_id=locked.pk,
            previous_state=previous,
            new_state=_state(locked),
            reason=(reason or locked.notes or ""),
        )
    return locked
