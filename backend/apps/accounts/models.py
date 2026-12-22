import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.core.models import TimeStampedModel


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "CUSTOMER", "Customer"
        AGENT = "AGENT", "Agent"
        SALES = "SALES", "Sales"
        ACCOUNTS = "ACCOUNTS", "Accounts"
        DOCUMENTS = "DOCUMENTS", "Documents"
        ADMIN = "ADMIN", "Admin"
        OWNER = "OWNER", "Owner"
        DEVELOPER = "DEVELOPER", "Developer"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    phone = models.CharField(max_length=20, blank=True, db_index=True)
    is_verified = models.BooleanField(default=False)


class CustomerProfile(TimeStampedModel):
    class Verification(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="customer_profile")
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    referral_code = models.CharField(max_length=32, blank=True, db_index=True)
    verification_status = models.CharField(
        max_length=16, choices=Verification.choices, default=Verification.PENDING
    )
    address = models.TextField(blank=True)
    city = models.CharField(max_length=120, blank=True)
    state = models.CharField(max_length=120, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    preferred_property_type = models.CharField(max_length=80, blank=True)
    preferred_project = models.ForeignKey(
        "projects.Project", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="interested_customer_profiles",
    )
    budget_min = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    budget_max = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    plot_size_requirement = models.CharField(max_length=120, blank=True)
    purchase_purpose = models.CharField(max_length=120, blank=True)
    expected_purchase_timeline = models.CharField(max_length=80, blank=True)
    communication_preference = models.CharField(max_length=30, default="PHONE")
    contact_consent = models.BooleanField(default=False)
    consent_updated_at = models.DateTimeField(null=True, blank=True)
    kyc_reference = models.CharField(max_length=160, blank=True)
    suspended = models.BooleanField(default=False)
    suspension_reason = models.TextField(blank=True)
    is_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Customer profile: {self.user.get_username()}"


def ensure_customer_profile(user):
    """Return the customer profile for a user, creating it if missing."""

    profile, _ = CustomerProfile.objects.get_or_create(user=user)
    return profile
