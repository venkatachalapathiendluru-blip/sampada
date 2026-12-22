import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.compliance.models import CashbackPlan
from apps.core.models import TimeStampedModel
from apps.purchases.models import CustomerPurchase


class CashbackSchedule(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending activation"
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    purchase = models.OneToOneField(
        CustomerPurchase, on_delete=models.PROTECT, related_name="cashback_schedule"
    )
    plan = models.ForeignKey(
        CashbackPlan, on_delete=models.PROTECT, related_name="schedules"
    )
    plan_version = models.PositiveIntegerField(default=1)
    plan_percentage = models.DecimalField(max_digits=7, decimal_places=3, default=100)
    cooling_period_months = models.PositiveSmallIntegerField(default=1)
    instalment_count = models.PositiveSmallIntegerField(default=24)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)
    monthly_amount = models.DecimalField(max_digits=14, decimal_places=2)
    final_instalment_amount = models.DecimalField(max_digits=14, decimal_places=2)
    start_date = models.DateField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    generated_at = models.DateTimeField(null=True, blank=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="generated_cashback_schedules",
    )
    is_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(instalment_count__gte=1) & Q(instalment_count__lte=60),
                name="cashback_schedule_instalment_count_range",
            ),
            models.CheckConstraint(
                condition=Q(total_amount__gt=0), name="cashback_schedule_total_positive"
            ),
        ]

    def __str__(self):
        return f"Cashback schedule {self.public_id}"


class CashbackInstalment(TimeStampedModel):
    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        DUE = "DUE", "Due"
        PENDING_APPROVAL = "PENDING_APPROVAL", "Pending approval"
        APPROVED = "APPROVED", "Approved"
        PAID = "PAID", "Paid"
        REJECTED = "REJECTED", "Rejected"
        ON_HOLD = "ON_HOLD", "On hold"
        CANCELLED = "CANCELLED", "Cancelled"
        REVERSAL_REQUESTED = "REVERSAL_REQUESTED", "Reversal requested"
        REVERSED = "REVERSED", "Reversed"

    schedule = models.ForeignKey(
        CashbackSchedule, on_delete=models.CASCADE, related_name="instalments"
    )
    number = models.PositiveSmallIntegerField()
    due_date = models.DateField()
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="approved_cashback_instalments",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    payment_reference = models.CharField(max_length=180, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["schedule", "number"]
        constraints = [
            models.UniqueConstraint(fields=["schedule", "number"], name="unique_instalment_number"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="cashback_instalment_amount_positive"),
        ]

    def __str__(self):
        return f"Instalment {self.number} ({self.status})"


class CashbackApproval(TimeStampedModel):
    instalment = models.OneToOneField(
        CashbackInstalment, on_delete=models.PROTECT, related_name="approval_record"
    )
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cashback_approvals"
    )
    approved_at = models.DateTimeField()
    reference = models.CharField(max_length=180)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Approval for instalment {self.instalment_id}"


class CashbackDisbursement(TimeStampedModel):
    instalment = models.OneToOneField(
        CashbackInstalment, on_delete=models.PROTECT, related_name="disbursement"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    reference = models.CharField(max_length=180)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cashback_disbursements"
    )
    recorded_at = models.DateTimeField()
    mode = models.CharField(max_length=40, blank=True)
    bank_reference = models.CharField(max_length=180, blank=True)
    evidence_reference = models.CharField(max_length=180, blank=True)
    reconciliation_status = models.CharField(max_length=20, default="PENDING")
    transaction_date = models.DateField(null=True, blank=True)
    is_demo = models.BooleanField(default=False)

    def __str__(self):
        return f"Disbursement {self.reference}"


class CashbackFundingAllocation(TimeStampedModel):
    class Status(models.TextChoices):
        PLANNED = "PLANNED", "Planned"
        FUNDED = "FUNDED", "Funded"
        PARTIALLY_ALLOCATED = "PARTIALLY_ALLOCATED", "Partially allocated"
        RECONCILED = "RECONCILED", "Reconciled"
        SUSPENDED = "SUSPENDED", "Suspended"

    plan = models.ForeignKey(CashbackPlan, on_delete=models.PROTECT, related_name="funding_allocations")
    legal_entity = models.CharField(max_length=180)
    funding_source = models.CharField(max_length=180)
    approved_amount = models.DecimalField(max_digits=14, decimal_places=2)
    actual_funded_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    allocated_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    reconciled_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    funded_at = models.DateTimeField(null=True, blank=True)
    evidence_reference = models.CharField(max_length=180, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PLANNED)
    notes = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(approved_amount__gte=0), name="funding_approved_nonnegative"),
            models.CheckConstraint(condition=Q(actual_funded_amount__gte=0), name="funding_actual_nonnegative"),
            models.CheckConstraint(condition=Q(allocated_amount__gte=0), name="funding_allocated_nonnegative"),
        ]

    @property
    def remaining_balance(self):
        return self.actual_funded_amount - self.allocated_amount
