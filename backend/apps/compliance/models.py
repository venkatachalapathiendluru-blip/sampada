import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Trim
from django.utils import timezone

from apps.core.models import TimeStampedModel
from apps.partners.models import CommissionPolicy


class CashbackPlanQuerySet(models.QuerySet):
    """Blocks bulk changes to financial terms once a plan version is frozen.

    A version becomes frozen as soon as it leaves DRAFT or any structured approval
    exists for it. Activation and deactivation services only change ``status`` and
    therefore remain allowed.
    """

    def _frozen_exists(self, pks=None):
        qs = self if pks is None else self.model.objects.filter(pk__in=pks)
        frozen = qs.exclude(status=CashbackPlan.Status.DRAFT).exists()
        if frozen:
            return True
        return ApprovalRecord.objects.filter(cashback_plan_id__in=qs.values("pk")).exists()

    def update(self, **kwargs):
        if set(kwargs) & set(CashbackPlan.FINANCIAL_TERM_FIELDS) and self._frozen_exists():
            raise ValidationError(
                "Approved cashback plan terms are immutable. Create a new draft version instead."
            )
        return super().update(**kwargs)

    def bulk_update(self, objs, fields, batch_size=None):
        if set(fields) & set(CashbackPlan.FINANCIAL_TERM_FIELDS):
            pks = [obj.pk for obj in objs if obj.pk is not None]
            if pks and self._frozen_exists(pks):
                raise ValidationError(
                    "Approved cashback plan terms are immutable. Create a new draft version instead."
                )
        return super().bulk_update(objs, fields, batch_size=batch_size)


class CashbackPlan(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING_REVIEW = "PENDING_REVIEW", "Pending review"
        LEGAL_REVIEW = "LEGAL_REVIEW", "Legal review"
        FINANCIAL_REVIEW = "FINANCIAL_REVIEW", "Financial review"
        APPROVED = "APPROVED", "Approved"
        ACTIVE = "ACTIVE", "Active"
        PAUSED = "PAUSED", "Paused"
        SUSPENDED = "SUSPENDED", "Suspended"
        EXPIRED = "EXPIRED", "Expired"
        REJECTED = "REJECTED", "Rejected"
        CLOSED = "CLOSED", "Closed"

    class PublicationStatus(models.TextChoices):
        UNPUBLISHED = "UNPUBLISHED", "Unpublished"
        PUBLISHED = "PUBLISHED", "Published"

    FINANCIAL_TERM_FIELDS = (
        "duration_months",
        "cooling_period_months",
        "payout_months",
        "proposed_total_percentage",
        "minimum_purchase_amount",
        "maximum_purchase_amount",
        "calculation_method",
    )

    family_id = models.UUIDField(default=uuid.uuid4, editable=False, db_index=True)
    version = models.PositiveIntegerField(default=1)
    supersedes = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="superseded_by",
    )
    name = models.CharField(max_length=160)
    duration_months = models.PositiveSmallIntegerField(default=25)
    cooling_period_months = models.PositiveSmallIntegerField(default=1)
    payout_months = models.PositiveSmallIntegerField(default=24)
    proposed_total_percentage = models.DecimalField(max_digits=7, decimal_places=3, default=100)
    minimum_purchase_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    maximum_purchase_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    calculation_method = models.CharField(max_length=40, default="PERCENTAGE_OF_PURCHASE")
    instalment_frequency = models.CharField(max_length=24, default="MONTHLY")
    terms_and_conditions = models.TextField(blank=True)
    funding_source_classification = models.CharField(max_length=80, blank=True)
    offer_start_date = models.DateField(null=True, blank=True)
    offer_end_date = models.DateField(null=True, blank=True)
    publication_status = models.CharField(
        max_length=16, choices=PublicationStatus.choices, default=PublicationStatus.UNPUBLISHED
    )
    eligible_projects = models.ManyToManyField(
        "projects.Project", blank=True, related_name="eligible_cashback_plans"
    )
    eligible_plots = models.ManyToManyField(
        "inventory.PropertyAllocation", blank=True, related_name="eligible_cashback_plans"
    )
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="created_cashback_plans",
    )
    legal_approval_reference = models.CharField(
        max_length=180,
        blank=True,
        help_text="Deprecated legacy free-text field. Not accepted as approval proof.",
    )
    financial_approval_reference = models.CharField(
        max_length=180,
        blank=True,
        help_text="Deprecated legacy free-text field. Not accepted as approval proof.",
    )
    description = models.TextField(blank=True)
    is_demo = models.BooleanField(default=True)

    objects = CashbackPlanQuerySet.as_manager()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["family_id", "version"], name="unique_plan_family_version"),
        ]

    def _current(self):
        if not self.pk:
            return None
        return (
            CashbackPlan.objects.only("status", *self.FINANCIAL_TERM_FIELDS)
            .filter(pk=self.pk)
            .first()
        )

    def terms_are_frozen(self):
        current = self._current()
        if current is None:
            return False
        if current.status != self.Status.DRAFT:
            return True
        return ApprovalRecord.objects.filter(cashback_plan_id=self.pk).exists()

    def _assert_terms_mutable(self):
        current = self._current()
        if current is None:
            return
        if not self.terms_are_frozen():
            return
        changed = [
            field
            for field in self.FINANCIAL_TERM_FIELDS
            if getattr(self, field) != getattr(current, field)
        ]
        if changed:
            raise ValidationError(
                "Approved cashback plan terms are immutable. Create a new draft version instead."
            )

    def save(self, *args, **kwargs):
        self._assert_terms_mutable()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        current = self._current()
        if current is not None and (
            current.status != self.Status.DRAFT
            or ApprovalRecord.objects.filter(cashback_plan_id=self.pk).exists()
        ):
            raise ValidationError("Activated or approved cashback plan versions cannot be deleted.")
        return super().delete(*args, **kwargs)

    def clean(self):
        super().clean()
        if self.status == self.Status.ACTIVE:
            approvals = ApprovalRecord.objects.filter(cashback_plan_id=self.pk)
            if approvals.count() < 2:
                raise ValidationError(
                    "A cashback plan can only be ACTIVE with structured legal and financial approvals."
                )

        if self.minimum_purchase_amount is not None and self.maximum_purchase_amount is not None:
            if self.minimum_purchase_amount > self.maximum_purchase_amount:
                raise ValidationError("Minimum purchase amount cannot exceed maximum purchase amount.")

    def is_publicly_applicable(self, *, project=None, allocation=None, amount=None, today=None):
        today = today or timezone.localdate()
        if self.status != self.Status.ACTIVE or self.publication_status != self.PublicationStatus.PUBLISHED:
            return False
        if self.offer_start_date and today < self.offer_start_date:
            return False
        if self.offer_end_date and today > self.offer_end_date:
            return False
        if amount is not None and (
            (self.minimum_purchase_amount is not None and amount < self.minimum_purchase_amount)
            or (self.maximum_purchase_amount is not None and amount > self.maximum_purchase_amount)
        ):
            return False
        if allocation is not None and self.eligible_plots.exists() and not self.eligible_plots.filter(pk=allocation.pk).exists():
            return False
        if project is not None and self.eligible_projects.exists() and not self.eligible_projects.filter(pk=project.pk).exists():
            return False
        return True

    def __str__(self):
        return f"{self.name} v{self.version} ({self.status})"


class AuditNote(TimeStampedModel):
    category = models.CharField(max_length=60)
    note = models.TextField()
    approved_by_label = models.CharField(max_length=160, blank=True)


class ApprovalRecord(TimeStampedModel):
    class ApprovalType(models.TextChoices):
        LEGAL = "LEGAL", "Legal"
        FINANCIAL = "FINANCIAL", "Financial"

    approval_type = models.CharField(max_length=16, choices=ApprovalType.choices)
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="given_approvals"
    )
    approved_at = models.DateTimeField(default=timezone.now)
    reference = models.CharField(max_length=180)
    notes = models.TextField(blank=True)
    record_creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approvals_for_records_created",
    )
    cashback_plan = models.ForeignKey(
        CashbackPlan, null=True, blank=True, on_delete=models.PROTECT, related_name="approvals"
    )
    commission_policy = models.ForeignKey(
        CommissionPolicy,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="approvals",
    )

    class Meta:
        ordering = ["approved_at"]
        constraints = [
            models.CheckConstraint(
                condition=(Q(cashback_plan__isnull=False) & Q(commission_policy__isnull=True))
                | (Q(cashback_plan__isnull=True) & Q(commission_policy__isnull=False)),
                name="approval_exactly_one_owner",
            ),
            models.CheckConstraint(
                condition=~Q(reference="") & Q(reference=Trim(F("reference"))),
                name="approval_reference_nonblank_trimmed",
            ),
            models.CheckConstraint(
                condition=~Q(approver=F("record_creator")), name="approval_not_self"
            ),
            models.UniqueConstraint(
                fields=["cashback_plan", "approval_type"],
                condition=Q(cashback_plan__isnull=False),
                name="uniq_cashback_approval_type",
            ),
            models.UniqueConstraint(
                fields=["cashback_plan", "approver"],
                condition=Q(cashback_plan__isnull=False),
                name="uniq_cashback_approver",
            ),
            models.UniqueConstraint(
                fields=["commission_policy", "approval_type"],
                condition=Q(commission_policy__isnull=False),
                name="uniq_commission_approval_type",
            ),
            models.UniqueConstraint(
                fields=["commission_policy", "approver"],
                condition=Q(commission_policy__isnull=False),
                name="uniq_commission_approver",
            ),
        ]

    def clean(self):
        super().clean()
        if not self.reference or self.reference.strip() != self.reference or not self.reference.strip():
            raise ValidationError(
                {"reference": "Approval reference must be non-empty and free of leading/trailing whitespace."}
            )
        if self.approver_id and self.record_creator_id and self.approver_id == self.record_creator_id:
            raise ValidationError({"approver": "The record creator cannot approve their own record."})

    def __str__(self):
        return f"{self.approval_type} approval by {self.approver_id} ({self.reference})"
