from django.contrib import admin

from .models import Project, ProjectDocument, ProjectImage, ProjectLocation


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "location", "property_type", "relationship_type", "publication_status", "is_demo", "updated_at")
    list_filter = ("publication_status", "property_type", "relationship_type", "is_demo")
    search_fields = ("name", "location", "slug", "developer_name", "seller_name", "legal_owner_name", "survey_numbers")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(ProjectLocation)
class ProjectLocationAdmin(admin.ModelAdmin):
    list_display = ("project", "city", "state", "coordinates_verified")
    list_filter = ("coordinates_verified",)
    search_fields = ("project__name", "city", "state")


@admin.register(ProjectDocument)
class ProjectDocumentAdmin(admin.ModelAdmin):
    list_display = ("project", "title", "document_type", "is_public", "verified", "created_at")
    list_filter = ("document_type", "is_public", "verified")
    search_fields = ("title", "project__name")


@admin.register(ProjectImage)
class ProjectImageAdmin(admin.ModelAdmin):
    list_display = ("project", "alt_text", "is_public", "verified", "display_order")
    list_filter = ("is_public", "verified")
    search_fields = ("project__name", "alt_text")
