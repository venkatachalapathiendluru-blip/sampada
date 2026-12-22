import uuid

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class AccountStatement(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ISSUED = "ISSUED", "Issued"
        VOID = "VOID", "Void"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="account_statements"
    )
    period_start = models.DateField()
    period_end = models.DateField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    summary = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-period_end"]

    def __str__(self):
        return f"Statement {self.public_id} ({self.period_start} to {self.period_end})"


class ReconciliationRecord(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        MATCHED = "MATCHED", "Matched"
        DISCREPANCY = "DISCREPANCY", "Discrepancy"

    reference = models.CharField(max_length=180, unique=True)
    kind = models.CharField(max_length=60, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    notes = models.TextField(blank=True)
    detail = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Reconciliation {self.reference} ({self.status})"


class FinancialLedgerEntry(TimeStampedModel):
    class Kind(models.TextChoices):
        INCOME = "INCOME", "Actual income"
        EXPENSE = "EXPENSE", "Actual expense"

    kind = models.CharField(max_length=12, choices=Kind.choices)
    project = models.ForeignKey(
        "projects.Project", null=True, blank=True, on_delete=models.PROTECT, related_name="financial_entries"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    entry_date = models.DateField()
    reference = models.CharField(max_length=180, unique=True)
    description = models.CharField(max_length=240, blank=True)
    is_reconciled = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta:
        ordering = ["-entry_date", "-created_at"]
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0), name="ledger_amount_positive")]
