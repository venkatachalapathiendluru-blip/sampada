from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.accounts.models import User
from apps.core.models import TimeStampedModel
from apps.core.validators import validate_upload


class AgentProfile(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="agent_profile")
    agent_code = models.CharField(max_length=32, unique=True)
    verification_status = models.CharField(max_length=24, default="PENDING")
    approved_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Agent {self.agent_code}"


class Developer(TimeStampedModel):
    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"
        SUSPENDED = "SUSPENDED", "Suspended"
        INACTIVE = "INACTIVE", "Inactive"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="developer_profile")
    name = models.CharField(max_length=180)
    contact_person = models.CharField(max_length=160, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    office_address = models.TextField(blank=True)
    registration_reference = models.CharField(max_length=180, blank=True)
    verification_status = models.CharField(max_length=16, choices=VerificationStatus.choices, default=VerificationStatus.PENDING)
    account_status = models.CharField(max_length=16, choices=VerificationStatus.choices, default=VerificationStatus.PENDING)
    admin_notes = models.TextField(blank=True)
    bank_details = models.TextField(blank=True, help_text="Restricted; never expose through public or agent APIs.")

    def __str__(self):
        return self.name


class DeveloperDocument(TimeStampedModel):
    developer = models.ForeignKey(Developer, on_delete=models.PROTECT, related_name="documents")
    title = models.CharField(max_length=180)
    document_type = models.CharField(max_length=40)
    reference = models.CharField(max_length=180, blank=True)
    file = models.FileField(upload_to="developer_documents/", blank=True, validators=[validate_upload])
    verified = models.BooleanField(default=False)
    is_confidential = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.developer.name}: {self.title}"


class Partnership(TimeStampedModel):
    class Type(models.TextChoices):
        DEVELOPMENT = "DEVELOPMENT", "Developer partnership"
        MARKETING_ONLY = "MARKETING_ONLY", "Marketing-only arrangement"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING_REVIEW = "PENDING_REVIEW", "Pending review"
        ACTIVE = "ACTIVE", "Active"
        EXPIRED = "EXPIRED", "Expired"
        TERMINATED = "TERMINATED", "Terminated"
        SUSPENDED = "SUSPENDED", "Suspended"

    developer = models.ForeignKey(Developer, on_delete=models.PROTECT, related_name="partnerships")
    partnership_type = models.CharField(max_length=20, choices=Type.choices)
    agreement_reference = models.CharField(max_length=180, unique=True)
    agreement_document = models.FileField(upload_to="partnership_agreements/", blank=True, validators=[validate_upload])
    start_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    marketing_authorized = models.BooleanField(default=False)
    inventory_authorized = models.BooleanField(default=False)
    pricing_terms = models.TextField(blank=True)
    commission_terms = models.TextField(blank=True)
    commission_basis = models.CharField(max_length=40, blank=True)
    payment_trigger = models.CharField(max_length=80, blank=True)
    payment_schedule = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    renewal_notes = models.TextField(blank=True)
    termination_notes = models.TextField(blank=True)

    def clean(self):
        super().clean()
        if self.start_date and self.expiry_date and self.expiry_date < self.start_date:
            raise ValidationError({"expiry_date": "Expiry date cannot be before the start date."})
        if self.status == self.Status.ACTIVE:
            if self.developer_id and self.developer.verification_status != Developer.VerificationStatus.VERIFIED:
                raise ValidationError("A partnership cannot be active until the developer is verified.")
            if not self.agreement_document:
                raise ValidationError({"agreement_document": "An agreement document is required for an active partnership."})
            if not self.marketing_authorized:
                raise ValidationError({"marketing_authorized": "Marketing authorization is required."})

    def __str__(self):
        return f"{self.developer.name} — {self.agreement_reference}"


class PartnershipProject(TimeStampedModel):
    partnership = models.ForeignKey(Partnership, on_delete=models.PROTECT, related_name="project_links")
    project = models.ForeignKey("projects.Project", on_delete=models.PROTECT, related_name="partnership_links")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["partnership", "project"], name="unique_partnership_project")]


class PartnershipInventory(TimeStampedModel):
    partnership = models.ForeignKey(Partnership, on_delete=models.PROTECT, related_name="inventory_allocations")
    allocation = models.OneToOneField("inventory.PropertyAllocation", on_delete=models.PROTECT, related_name="partnership_allocation")
    authorized_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    def clean(self):
        super().clean()
        if self.partnership_id and self.allocation_id:
            if not PartnershipProject.objects.filter(partnership_id=self.partnership_id, project_id=self.allocation.project_id).exists():
                raise ValidationError("The partnership is not authorized for this project's inventory.")


class CommissionPolicy(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        LEGAL_REVIEW = "LEGAL_REVIEW", "Legal review"
        APPROVED = "APPROVED", "Approved"
        ACTIVE = "ACTIVE", "Active"
        DISABLED = "DISABLED", "Disabled"

    name = models.CharField(max_length=120)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    policy_document_reference = models.CharField(max_length=180, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="created_commission_policies",
    )
    legal_approval_reference = models.CharField(
        max_length=180, blank=True,
        help_text="Deprecated legacy free-text field. Not accepted as approval proof.",
    )
    financial_approval_reference = models.CharField(
        max_length=180, blank=True,
        help_text="Deprecated legacy free-text field. Not accepted as approval proof.",
    )
    effective_from = models.DateField(null=True, blank=True)

    def clean(self):
        super().clean()
        if self.pk and self.status == self.Status.ACTIVE:
            from apps.compliance.models import ApprovalRecord

            if ApprovalRecord.objects.filter(commission_policy_id=self.pk).count() < 2:
                raise ValidationError(
                    "A commission policy can only be ACTIVE with structured legal and financial approvals."
                )

    def __str__(self):
        return f"{self.name} ({self.status})"


class Referral(TimeStampedModel):
    class Status(models.TextChoices):
        NEW = "NEW", "New"
        CONTACTED = "CONTACTED", "Contacted"
        CONVERTED = "CONVERTED", "Converted"
        LOST = "LOST", "Lost"

    agent_profile = models.ForeignKey(
        AgentProfile, on_delete=models.PROTECT, related_name="referrals"
    )
    code = models.CharField(max_length=32, db_index=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="referrals",
    )
    purchase_application = models.ForeignKey(
        "purchases.PurchaseApplication", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="referrals",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.NEW)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Referral {self.code} by {self.agent_profile.agent_code}"


class CommissionEntry(TimeStampedModel):
    """Commission liability record. Calculations/payouts stay disabled by default."""

    class Status(models.TextChoices):
        DISABLED = "DISABLED", "Disabled"
        DRAFT = "DRAFT", "Draft"
        APPROVED = "APPROVED", "Approved"
        PAID = "PAID", "Paid"
        EARNED = "EARNED", "Earned"
        PAYABLE = "PAYABLE", "Payable"
        REVERSED = "REVERSED", "Reversed"
        CANCELLED = "CANCELLED", "Cancelled"

    policy = models.ForeignKey(
        CommissionPolicy, null=True, blank=True, on_delete=models.PROTECT,
        related_name="entries",
    )
    agent_profile = models.ForeignKey(
        AgentProfile, on_delete=models.PROTECT, related_name="commission_entries"
    )
    purchase = models.ForeignKey(
        "purchases.CustomerPurchase", null=True, blank=True, on_delete=models.PROTECT,
        related_name="commission_entries",
    )
    partnership = models.ForeignKey(Partnership, null=True, blank=True, on_delete=models.PROTECT, related_name="commission_entries")
    project = models.ForeignKey("projects.Project", null=True, blank=True, on_delete=models.PROTECT, related_name="commission_entries")
    allocation = models.ForeignKey("inventory.PropertyAllocation", null=True, blank=True, on_delete=models.PROTECT, related_name="commission_entries")
    calculation_basis = models.CharField(max_length=40, blank=True)
    commission_rate = models.DecimalField(max_digits=7, decimal_places=3, null=True, blank=True)
    base_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    tax_deduction = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    payment_reference = models.CharField(max_length=180, blank=True)
    earned_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    reversal_reason = models.TextField(blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DISABLED)
    reference = models.CharField(max_length=180, blank=True)
    is_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if self.pk:
            current = (
                CommissionEntry.objects.only("amount", "policy_id", "purchase_id")
                .filter(pk=self.pk)
                .first()
            )
            if current is not None and (
                current.amount != self.amount
                or current.policy_id != self.policy_id
                or current.purchase_id != self.purchase_id
            ):
                raise ValidationError(
                    "Commission amount, policy, and purchase are immutable after creation."
                )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Commission {self.amount} for {self.agent_profile.agent_code}"
