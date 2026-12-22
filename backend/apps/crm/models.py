from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.projects.models import Project


class Lead(TimeStampedModel):
    class Status(models.TextChoices):
        NEW = "NEW", "New"
        ASSIGNED = "ASSIGNED", "Assigned"
        CONTACTED = "CONTACTED", "Contacted"
        INTERESTED = "INTERESTED", "Interested"
        SITE_VISIT_SCHEDULED = "SITE_VISIT_SCHEDULED", "Site visit scheduled"
        SITE_VISIT_COMPLETED = "SITE_VISIT_COMPLETED", "Site visit completed"
        SITE_VISIT = "SITE_VISIT", "Site visit"
        QUALIFIED = "QUALIFIED", "Qualified"
        NEGOTIATION = "NEGOTIATION", "Negotiation"
        RESERVATION = "RESERVATION", "Reservation"
        FOLLOW_UP_REQUIRED = "FOLLOW_UP_REQUIRED", "Follow-up required"
        CONVERTED = "CONVERTED", "Converted"
        LOST = "LOST", "Lost"

    full_name = models.CharField(max_length=160)
    phone = models.CharField(max_length=20, db_index=True)
    email = models.EmailField(blank=True)
    interested_project = models.ForeignKey(Project, null=True, blank=True, on_delete=models.SET_NULL)
    message = models.TextField(blank=True)
    source = models.CharField(max_length=60, default="WEBSITE")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="crm_leads",
        help_text="Owning agent. NULL means unassigned and visible only to administrative queues.",
    )
    assigned_agent_label = models.CharField(max_length=160, blank=True)
    consent_to_contact = models.BooleanField(default=False)
    priority = models.CharField(max_length=16, default="NORMAL")
    budget_min = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    budget_max = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    requirements = models.TextField(blank=True)
    next_follow_up_at = models.DateTimeField(null=True, blank=True)
    last_contacted_at = models.DateTimeField(null=True, blank=True)
    interested_property = models.ForeignKey(
        "inventory.PropertyAllocation", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="crm_leads",
    )

    def __str__(self):
        return f"{self.full_name} ({self.phone})"


class Enquiry(TimeStampedModel):
    """Public enquiry submitted through the website contact/enquiry form."""

    class Status(models.TextChoices):
        NEW = "NEW", "New"
        CONTACTED = "CONTACTED", "Contacted"
        CLOSED = "CLOSED", "Closed"

    full_name = models.CharField(max_length=160)
    phone = models.CharField(max_length=20, db_index=True)
    email = models.EmailField(blank=True)
    project = models.ForeignKey(Project, null=True, blank=True, on_delete=models.SET_NULL)
    message = models.TextField(blank=True)
    consent_to_contact = models.BooleanField(default=False)
    source = models.CharField(max_length=60, default="WEBSITE")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.NEW)
    assigned_agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="assigned_enquiries",
    )
    is_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Enquiries"

    def __str__(self):
        return f"Enquiry {self.full_name} ({self.phone})"


class LeadAssignment(TimeStampedModel):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="assignments")
    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="lead_assignments"
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="lead_assignments_made",
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Lead {self.lead_id} assigned to {self.agent_id}"


class CustomerFollowUp(TimeStampedModel):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="follow_ups")
    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="lead_follow_ups"
    )
    note = models.TextField()
    next_action_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Follow-up for lead {self.lead_id}"


class LeadActivity(TimeStampedModel):
    class ActivityType(models.TextChoices):
        CALL = "CALL", "Call"
        WHATSAPP = "WHATSAPP", "WhatsApp conversation"
        MEETING = "MEETING", "Meeting"
        SITE_VISIT = "SITE_VISIT", "Site visit"
        DOCUMENT_SHARED = "DOCUMENT_SHARED", "Document shared"
        CUSTOMER_FEEDBACK = "CUSTOMER_FEEDBACK", "Customer feedback"
        NEGOTIATION = "NEGOTIATION", "Negotiation update"

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="activities")
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="crm_activities")
    activity_type = models.CharField(max_length=24, choices=ActivityType.choices)
    occurred_at = models.DateTimeField()
    summary = models.TextField()
    next_action = models.CharField(max_length=240, blank=True)
    next_follow_up_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-occurred_at", "-created_at"]


class SiteVisit(TimeStampedModel):
    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        CONFIRMED = "CONFIRMED", "Confirmed"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"
        NO_SHOW = "NO_SHOW", "No show"

    lead = models.ForeignKey(Lead, on_delete=models.PROTECT, related_name="site_visits")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="site_visits")
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="site_visits")
    selected_plots = models.ManyToManyField("inventory.PropertyAllocation", blank=True, related_name="site_visits")
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assigned_site_visits")
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField(null=True, blank=True)
    meeting_location = models.CharField(max_length=240, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED)
    customer_feedback = models.TextField(blank=True)
    next_action = models.CharField(max_length=240, blank=True)

    class Meta:
        ordering = ["starts_at"]
