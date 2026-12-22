import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import TimeStampedModel
from apps.projects.models import Project


class Plot(TimeStampedModel):
    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        RESERVED = "RESERVED", "Reserved"
        BOOKED = "BOOKED", "Booked"
        AGREEMENT = "AGREEMENT", "Agreement"
        REGISTERED = "REGISTERED", "Registered"
        SOLD = "SOLD", "Sold"
        BLOCKED = "BLOCKED", "Blocked"

    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="plots")
    plot_number = models.CharField(max_length=60)
    dimensions = models.CharField(max_length=100, blank=True)
    area_sqft = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    indicative_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    is_public = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["project", "plot_number"], name="unique_plot_per_project")
        ]

    def __str__(self):
        return f"{self.project.name} — {self.plot_number}"


class PropertyAllocation(TimeStampedModel):
    """A sellable allocation of a project that a purchase can reference."""

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        RESERVED = "RESERVED", "Reserved"
        BOOKED = "BOOKED", "Booked"
        SOLD = "SOLD", "Sold"
        BLOCKED = "BLOCKED", "Blocked"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    project = models.ForeignKey(
        Project, on_delete=models.PROTECT, related_name="allocations"
    )
    code = models.CharField(max_length=60)
    label = models.CharField(max_length=160, blank=True)
    dimensions = models.CharField(max_length=100, blank=True)
    allocation_value = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    area_sqft = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    area_sqyd = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    facing = models.CharField(max_length=40, blank=True)
    road_width = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    base_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    additional_charges = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_customer_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    cashback_plan = models.ForeignKey(
        "compliance.CashbackPlan", null=True, blank=True, on_delete=models.PROTECT,
        related_name="eligible_allocations",
        help_text="Explicit active plan for this allocation. Blank means no cashback offer applies.",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    is_public = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["project", "code"]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "code"], name="unique_allocation_code_per_project"
            )
        ]

    def __str__(self):
        return f"{self.project.name} — {self.code}"

    @property
    def plot_number(self):
        """The existing allocation code is the canonical plot number."""
        return self.code

    def clean(self):
        super().clean()
        if self.base_price is not None and self.base_price < 0:
            raise ValidationError({"base_price": "Base price cannot be negative."})
        if self.additional_charges is not None and self.additional_charges < 0:
            raise ValidationError({"additional_charges": "Additional charges cannot be negative."})
        if self.total_customer_price is not None and self.total_customer_price < 0:
            raise ValidationError({"total_customer_price": "Total price cannot be negative."})
        if self.base_price is not None and self.total_customer_price is not None:
            expected = self.base_price + (self.additional_charges or 0)
            if self.total_customer_price != expected:
                raise ValidationError({"total_customer_price": "Total price must equal base price plus additional charges."})


class AllocationReservation(TimeStampedModel):
    class Status(models.TextChoices):
        HELD = "HELD", "Held"
        CONFIRMED = "CONFIRMED", "Confirmed"
        EXPIRED = "EXPIRED", "Expired"
        CANCELLED = "CANCELLED", "Cancelled"

    allocation = models.ForeignKey(
        PropertyAllocation, on_delete=models.PROTECT, related_name="reservations"
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="allocation_reservations"
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.HELD)
    expires_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["allocation"],
                condition=models.Q(status__in=["HELD", "CONFIRMED"]),
                name="one_active_reservation_per_allocation",
            )
        ]

    def clean(self):
        super().clean()
        if self.status == self.Status.HELD and self.expires_at is None:
            raise ValidationError({"expires_at": "A held reservation requires an expiry."})

    def __str__(self):
        return f"Reservation {self.allocation.code} for {self.customer_id}"
