from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.core.validators import validate_upload


class Project(TimeStampedModel):
    class Publication(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        REVIEW = "REVIEW", "Under review"
        PUBLISHED = "PUBLISHED", "Published"
        ARCHIVED = "ARCHIVED", "Archived"

    class PropertyType(models.TextChoices):
        RESIDENTIAL_PLOT = "RESIDENTIAL_PLOT", "Residential plot"
        RESIDENTIAL_LAYOUT = "RESIDENTIAL_LAYOUT", "Residential layout"
        LAND_PARCEL = "LAND_PARCEL", "Land parcel"
        OTHER = "OTHER", "Other"

    class RelationshipType(models.TextChoices):
        COMPANY_OWNED = "COMPANY_OWNED", "EDR-owned inventory"
        DEVELOPER_PARTNERSHIP = "DEVELOPER_PARTNERSHIP", "Developer partnership"
        MARKETING_ONLY = "MARKETING_ONLY", "Marketing-only introduction"
        PENDING_REVIEW = "PENDING_REVIEW", "Ownership relationship being confirmed"

    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True)
    location = models.CharField(max_length=240)
    description = models.TextField(blank=True)
    short_description = models.CharField(max_length=240, blank=True)
    property_type = models.CharField(
        max_length=24, choices=PropertyType.choices, default=PropertyType.OTHER
    )
    relationship_type = models.CharField(
        max_length=32,
        choices=RelationshipType.choices,
        default=RelationshipType.PENDING_REVIEW,
        help_text="How EDR is related to the actual property owner or seller.",
    )
    legal_owner_name = models.CharField(
        max_length=180,
        blank=True,
        help_text="Actual legal owner, landowner or developer. Do not use EDR unless legally accurate.",
    )
    seller_name = models.CharField(
        max_length=180,
        blank=True,
        help_text="Legal seller named in the applicable sale documentation.",
    )
    edr_role = models.CharField(
        max_length=180,
        blank=True,
        help_text="Customer-facing description of EDR's role for this project.",
    )
    developer_name = models.CharField(max_length=180, blank=True)
    survey_numbers = models.CharField(max_length=240, blank=True)
    land_area_sqyd = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    land_area_sqft = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    layout_approval_status = models.CharField(max_length=40, default="NOT_VERIFIED")
    layout_approval_reference = models.CharField(max_length=180, blank=True)
    rera_status = models.CharField(max_length=40, default="NOT_APPLICABLE")
    rera_number = models.CharField(max_length=120, blank=True)
    hero_image_url = models.URLField(blank=True)
    publication_status = models.CharField(
        max_length=20, choices=Publication.choices, default=Publication.DRAFT
    )
    verified_title_status = models.CharField(max_length=40, default="NOT_VERIFIED")
    approval_reference = models.CharField(max_length=160, blank=True)
    documents_status = models.CharField(max_length=40, default="NOT_VERIFIED")
    display_order = models.PositiveSmallIntegerField(default=0)
    is_demo = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name


class ProjectLocation(TimeStampedModel):
    project = models.OneToOneField(
        Project, on_delete=models.CASCADE, related_name="structured_location"
    )
    address = models.TextField(blank=True)
    city = models.CharField(max_length=120, blank=True)
    district = models.CharField(max_length=120, blank=True)
    state = models.CharField(max_length=120, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    map_url = models.URLField(blank=True)
    coordinates_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"Location for {self.project.name}"


class ProjectDocument(TimeStampedModel):
    class DocumentType(models.TextChoices):
        TITLE = "TITLE", "Title document"
        APPROVAL = "APPROVAL", "Approval"
        LAYOUT = "LAYOUT", "Layout"
        SURVEY = "SURVEY", "Survey"
        BROCHURE = "BROCHURE", "Brochure"
        OTHER = "OTHER", "Other"

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="documents"
    )
    document_type = models.CharField(max_length=20, choices=DocumentType.choices)
    title = models.CharField(max_length=180)
    reference = models.CharField(max_length=180, blank=True)
    file = models.FileField(upload_to="project_documents/", blank=True, validators=[validate_upload])
    is_public = models.BooleanField(default=False)
    verified = models.BooleanField(default=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )

    def __str__(self):
        return f"{self.project.name}: {self.title}"


class ProjectImage(TimeStampedModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    image = models.FileField(upload_to="project_images/", validators=[validate_upload])
    alt_text = models.CharField(max_length=180)
    caption = models.CharField(max_length=240, blank=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_public = models.BooleanField(default=False)
    verified = models.BooleanField(default=False)

    class Meta:
        ordering = ["display_order", "id"]

    def __str__(self):
        return f"Image for {self.project.name}: {self.alt_text}"
