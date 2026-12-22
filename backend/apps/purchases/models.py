import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.compliance.models import CashbackPlan
from apps.core.models import TimeStampedModel
from apps.core.validators import validate_upload
from apps.inventory.models import PropertyAllocation
from apps.projects.models import Project


def new_public_id():
    return uuid.uuid4()


class PurchaseApplication(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    class Source(models.TextChoices):
        WEB = "WEB", "Website"
        AGENT = "AGENT", "Agent"
        ADMIN = "ADMIN", "Admin"

    public_id = models.UUIDField(default=new_public_id, unique=True, editable=False)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="purchase_applications",
    )
    project = models.ForeignKey(
        Project, on_delete=models.PROTECT, related_name="purchase_applications"
    )
    allocation = models.ForeignKey(
        PropertyAllocation, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="purchase_applications",
    )
    plan = models.ForeignKey(
        CashbackPlan, null=True, blank=True, on_delete=models.PROTECT,
        related_name="purchase_applications",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.SUBMITTED)
    source = models.CharField(max_length=12, choices=Source.choices, default=Source.WEB)
    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="agent_purchase_applications",
    )
    referral_code = models.CharField(max_length=32, blank=True)
    notes = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="reviewed_purchase_applications",
    )
    rejection_reason = models.TextField(blank=True)
    is_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="purchase_application_amount_positive"),
        ]

    def clean(self):
        super().clean()
        if self.amount is not None and self.amount <= 0:
            raise ValidationError({"amount": "Purchase amount must be greater than zero."})
        if self.allocation_id and self.project_id and self.allocation.project_id != self.project_id:
            raise ValidationError({"allocation": "Allocation does not belong to the selected project."})

    def __str__(self):
        return f"Purchase application {self.public_id}"


class CustomerPurchase(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    public_id = models.UUIDField(default=new_public_id, unique=True, editable=False)
    application = models.OneToOneField(
        PurchaseApplication, on_delete=models.PROTECT, related_name="purchase"
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="purchases"
    )
    project = models.ForeignKey(
        Project, on_delete=models.PROTECT, related_name="purchases"
    )
    allocation = models.ForeignKey(
        PropertyAllocation, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="purchases",
    )
    plan = models.ForeignKey(
        CashbackPlan, null=True, blank=True, on_delete=models.PROTECT,
        related_name="purchases",
    )
    purchase_amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    cooling_period_months = models.PositiveSmallIntegerField(default=1)
    instalment_count = models.PositiveSmallIntegerField(default=24)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="approved_purchases",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    is_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(purchase_amount__gt=0), name="customer_purchase_amount_positive"),
        ]

    def __str__(self):
        return f"Purchase {self.public_id}"


class PurchaseAgreement(TimeStampedModel):
    purchase = models.OneToOneField(
        CustomerPurchase, on_delete=models.CASCADE, related_name="agreement"
    )
    reference = models.CharField(max_length=180)
    document = models.FileField(upload_to="purchase_agreements/", blank=True, validators=[validate_upload])
    signed_at = models.DateTimeField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"Agreement {self.reference}"


class PurchaseDocument(TimeStampedModel):
    class DocumentType(models.TextChoices):
        AGREEMENT = "AGREEMENT", "Purchase agreement"
        REGISTRATION = "REGISTRATION", "Registration document"
        ALLOCATION = "ALLOCATION", "Allocation details"
        RECEIPT = "RECEIPT", "Receipt"
        STATEMENT = "STATEMENT", "Account statement"
        OTHER = "OTHER", "Other"

    purchase = models.ForeignKey(
        CustomerPurchase, null=True, blank=True, on_delete=models.CASCADE,
        related_name="documents",
    )
    application = models.ForeignKey(
        PurchaseApplication, null=True, blank=True, on_delete=models.CASCADE,
        related_name="documents",
    )
    document_type = models.CharField(max_length=20, choices=DocumentType.choices)
    title = models.CharField(max_length=180)
    file = models.FileField(upload_to="purchase_documents/", blank=True, validators=[validate_upload])
    is_verified = models.BooleanField(default=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(Q(purchase__isnull=False) & Q(application__isnull=True))
                | (Q(purchase__isnull=True) & Q(application__isnull=False)),
                name="purchase_document_exactly_one_owner",
            )
        ]

    def __str__(self):
        return f"{self.get_document_type_display()}: {self.title}"


class PurchasePayment(TimeStampedModel):
    """Payment submitted against an approved CustomerPurchase.

    Kept separate from ``transactions.PaymentRecord`` (which is bound to legacy
    plot ``Booking`` rows and protected by Phase 1 immutability triggers) so the
    new purchase flow does not weaken those guarantees.
    """

    class Status(models.TextChoices):
        RECORDED = "RECORDED", "Recorded"
        PENDING_VERIFICATION = "PENDING_VERIFICATION", "Pending verification"
        PROCESSING = "PROCESSING", "Processing"
        VERIFIED = "VERIFIED", "Verified"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"
        OVERDUE = "OVERDUE", "Overdue"
        REJECTED = "REJECTED", "Rejected"
        REVERSAL_REQUESTED = "REVERSAL_REQUESTED", "Reversal requested"
        REVERSED = "REVERSED", "Reversed"

    public_id = models.UUIDField(default=new_public_id, unique=True, editable=False)
    purchase = models.ForeignKey(
        CustomerPurchase, on_delete=models.PROTECT, related_name="payments"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    payment_mode = models.CharField(max_length=30, blank=True)
    reference = models.CharField(max_length=180, blank=True)
    bank_reference = models.CharField(max_length=180, blank=True)
    transaction_date = models.DateField(null=True, blank=True)
    reconciliation_status = models.CharField(max_length=20, default="PENDING")
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.RECORDED)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="purchase_payments_submitted"
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="purchase_payments_verified",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    reversal_of = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="reversals"
    )
    reversal_reason = models.TextField(blank=True)
    reversal_requested_at = models.DateTimeField(null=True, blank=True)
    reversed_at = models.DateTimeField(null=True, blank=True)
    reversal_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="purchase_payments_reversals_approved",
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(verified_by=models.F("submitted_by")),
                name="purchase_payment_creator_not_verifier",
            ),
            models.CheckConstraint(
                condition=models.Q(reversal_of__isnull=True) | models.Q(amount__lte=0),
                name="purchase_payment_reversal_nonpositive",
            ),
        ]

    def __str__(self):
        return f"Purchase payment {self.public_id}"


class PurchasePaymentReceipt(TimeStampedModel):
    payment = models.ForeignKey(
        PurchasePayment, on_delete=models.CASCADE, related_name="receipts"
    )
    file = models.FileField(upload_to="purchase_payment_receipts/", blank=True, validators=[validate_upload])
    reference = models.CharField(max_length=180, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"Receipt for {self.payment_id}"
