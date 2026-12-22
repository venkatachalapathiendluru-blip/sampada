from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max

from apps.accounts.permissions import require_permission
from apps.core.audit import record_audit_event
from apps.partners.models import CommissionPolicy

from .models import ApprovalRecord, CashbackPlan

APPROVAL_PERMISSION = {
    ApprovalRecord.ApprovalType.LEGAL: "approval.legal",
    ApprovalRecord.ApprovalType.FINANCIAL: "approval.financial",
}

_TARGETS = {
    CashbackPlan: "cashback_plan",
    CommissionPolicy: "commission_policy",
}


def _owner_field(model):
    return _TARGETS[model]


def _normalize_reference(reference):
    if reference is None:
        raise ValidationError({"reference": "Approval reference is required."})
    normalized = str(reference).strip()
    if not normalized:
        raise ValidationError({"reference": "Approval reference must not be blank."})
    return normalized


def _grant_approval(*, actor, plan, approval_type, reference, notes=""):
    if approval_type not in APPROVAL_PERMISSION:
        raise ValidationError({"approval_type": "Unknown approval type."})
    require_permission(actor, APPROVAL_PERMISSION[approval_type])
    normalized_reference = _normalize_reference(reference)
    model = type(plan)
    if model not in _TARGETS:
        raise ValidationError("Unsupported approval target.")
    owner_field = _owner_field(model)
    with transaction.atomic():
        locked = model.objects.select_for_update().get(pk=plan.pk)
        if locked.status == "ACTIVE":
            raise ValidationError("Approvals cannot be changed while the record is ACTIVE.")
        if locked.created_by_id is None:
            raise ValidationError("The record creator must be set before granting approvals.")
        if locked.created_by_id == actor.pk:
            raise ValidationError("The record creator cannot approve their own record.")
        owner_filter = {owner_field: locked}
        if ApprovalRecord.objects.filter(approval_type=approval_type, **owner_filter).exists():
            raise ValidationError(f"A {approval_type} approval already exists for this record.")
        if ApprovalRecord.objects.filter(approver=actor, **owner_filter).exists():
            raise ValidationError("The same user cannot provide both legal and financial approval.")
        approval = ApprovalRecord.objects.create(
            approval_type=approval_type,
            approver=actor,
            reference=normalized_reference,
            notes=notes or "",
            record_creator_id=locked.created_by_id,
            **owner_filter,
        )
        record_audit_event(
            actor=actor,
            action="APPROVAL_GRANTED",
            object_type=model.__name__,
            object_id=locked.pk,
            new_state={"approval_type": approval_type, "approver_id": actor.pk, "reference": normalized_reference},
            reference=normalized_reference,
        )
    return approval


def grant_cashback_approval(*, actor, plan, approval_type, reference, notes=""):
    return _grant_approval(actor=actor, plan=plan, approval_type=approval_type, reference=reference, notes=notes)


def grant_commission_approval(*, actor, policy, approval_type, reference, notes=""):
    return _grant_approval(actor=actor, plan=policy, approval_type=approval_type, reference=reference, notes=notes)


def _validate_approvals(locked, owner_field):
    approvals = list(ApprovalRecord.objects.select_for_update().filter(**{owner_field: locked}))
    legal = [a for a in approvals if a.approval_type == ApprovalRecord.ApprovalType.LEGAL]
    financial = [a for a in approvals if a.approval_type == ApprovalRecord.ApprovalType.FINANCIAL]
    if len(legal) != 1 or len(financial) != 1:
        raise ValidationError("Activation requires exactly one legal and one financial approval.")
    legal_approval, financial_approval = legal[0], financial[0]
    if legal_approval.approver_id == financial_approval.approver_id:
        raise ValidationError("Legal and financial approvals must be provided by different users.")
    if locked.created_by_id in {legal_approval.approver_id, financial_approval.approver_id}:
        raise ValidationError("The record creator cannot approve their own record.")
    return legal_approval, financial_approval


def _activate(*, actor, plan):
    require_permission(actor, "plan.activate")
    model = type(plan)
    if model not in _TARGETS:
        raise ValidationError("Unsupported approval target.")
    owner_field = _owner_field(model)
    with transaction.atomic():
        locked = model.objects.select_for_update().get(pk=plan.pk)
        if locked.status == "ACTIVE":
            raise ValidationError("Record is already ACTIVE.")
        if locked.created_by_id is None:
            raise ValidationError("The record creator must be set before activation.")
        _validate_approvals(locked, owner_field)
        previous = locked.status
        locked.status = "ACTIVE"
        locked.save(update_fields=["status", "updated_at"])
        record_audit_event(
            actor=actor,
            action="PLAN_ACTIVATED",
            object_type=model.__name__,
            object_id=locked.pk,
            previous_state={"status": previous},
            new_state={"status": "ACTIVE"},
            reason="Activated through controlled approval service.",
        )
    return locked


def activate_cashback_plan(*, actor, plan):
    return _activate(actor=actor, plan=plan)


def activate_commission_policy(*, actor, policy):
    return _activate(actor=actor, plan=policy)


def _deactivate(*, actor, plan, new_status, reason):
    require_permission(actor, "plan.deactivate")
    if new_status not in {"PAUSED", "SUSPENDED", "EXPIRED", "CLOSED"}:
        raise ValidationError("Deactivation target must be PAUSED, SUSPENDED, EXPIRED or CLOSED.")
    model = type(plan)
    if model not in _TARGETS:
        raise ValidationError("Unsupported approval target.")
    with transaction.atomic():
        locked = model.objects.select_for_update().get(pk=plan.pk)
        if locked.status != "ACTIVE":
            raise ValidationError("Only ACTIVE records can be deactivated.")
        previous = locked.status
        locked.status = new_status
        locked.save(update_fields=["status", "updated_at"])
        record_audit_event(
            actor=actor,
            action="PLAN_DEACTIVATED",
            object_type=model.__name__,
            object_id=locked.pk,
            previous_state={"status": previous},
            new_state={"status": new_status},
            reason=reason or "",
        )
    return locked


def deactivate_cashback_plan(*, actor, plan, new_status="PAUSED", reason=""):
    return _deactivate(actor=actor, plan=plan, new_status=new_status, reason=reason)


def deactivate_commission_policy(*, actor, policy, new_status="PAUSED", reason=""):
    return _deactivate(actor=actor, plan=policy, new_status=new_status, reason=reason)


def create_cashback_plan_version(*, actor, plan, **overrides):
    """Create a fresh DRAFT version of a frozen plan instead of editing approved terms."""
    require_permission(actor, "plan.version")
    name = overrides.get("name")
    description = overrides.get("description")
    with transaction.atomic():
        previous = CashbackPlan.objects.select_for_update().get(pk=plan.pk)
        if previous.status == CashbackPlan.Status.DRAFT and not ApprovalRecord.objects.filter(
            cashback_plan=previous
        ).exists():
            raise ValidationError("Draft plans can be edited directly; versioning is for frozen plans.")
        next_version = (
            CashbackPlan.objects.filter(family_id=previous.family_id).aggregate(Max("version"))[
                "version__max"
            ]
            or previous.version
        ) + 1
        replacement = CashbackPlan.objects.create(
            family_id=previous.family_id,
            version=next_version,
            supersedes=previous,
            name=name or previous.name,
            duration_months=overrides.get("duration_months", previous.duration_months),
            cooling_period_months=overrides.get(
                "cooling_period_months", previous.cooling_period_months
            ),
            payout_months=overrides.get("payout_months", previous.payout_months),
            proposed_total_percentage=overrides.get(
                "proposed_total_percentage", previous.proposed_total_percentage
            ),
            minimum_purchase_amount=overrides.get("minimum_purchase_amount", previous.minimum_purchase_amount),
            maximum_purchase_amount=overrides.get("maximum_purchase_amount", previous.maximum_purchase_amount),
            calculation_method=overrides.get("calculation_method", previous.calculation_method),
            instalment_frequency=overrides.get("instalment_frequency", previous.instalment_frequency),
            terms_and_conditions=overrides.get("terms_and_conditions", previous.terms_and_conditions),
            funding_source_classification=overrides.get("funding_source_classification", previous.funding_source_classification),
            offer_start_date=overrides.get("offer_start_date", previous.offer_start_date),
            offer_end_date=overrides.get("offer_end_date", previous.offer_end_date),
            publication_status=CashbackPlan.PublicationStatus.UNPUBLISHED,
            status=CashbackPlan.Status.DRAFT,
            created_by=actor,
            description=description if description is not None else previous.description,
            is_demo=previous.is_demo,
        )
        replacement.eligible_projects.set(previous.eligible_projects.all())
        replacement.eligible_plots.set(previous.eligible_plots.all())
        record_audit_event(
            actor=actor,
            action="CASHBACK_PLAN_VERSION_CREATED",
            object_type="CashbackPlan",
            object_id=replacement.pk,
            previous_state={"plan_id": previous.pk, "version": previous.version},
            new_state={"plan_id": replacement.pk, "version": replacement.version},
            reason="Approved terms are immutable; a new draft version was created.",
        )
    return replacement
