from django.contrib import admin

from .models import CustomerFollowUp, Enquiry, Lead, LeadActivity, LeadAssignment, SiteVisit


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "interested_project", "status", "source", "created_at")
    list_filter = ("status", "source")
    search_fields = ("full_name", "phone", "email")


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "project", "status", "source", "created_at")
    list_filter = ("status", "source")
    search_fields = ("full_name", "phone", "email")


@admin.register(LeadAssignment)
class LeadAssignmentAdmin(admin.ModelAdmin):
    list_display = ("lead", "agent", "assigned_by", "created_at")
    search_fields = ("lead__full_name", "agent__username")


@admin.register(CustomerFollowUp)
class CustomerFollowUpAdmin(admin.ModelAdmin):
    list_display = ("lead", "agent", "status", "next_action_at", "created_at")
    list_filter = ("status",)
    search_fields = ("lead__full_name",)


@admin.register(LeadActivity)
class LeadActivityAdmin(admin.ModelAdmin):
    list_display = ("lead", "agent", "activity_type", "occurred_at", "next_follow_up_at")
    list_filter = ("activity_type",)
    search_fields = ("lead__full_name", "summary")


@admin.register(SiteVisit)
class SiteVisitAdmin(admin.ModelAdmin):
    list_display = ("lead", "project", "agent", "starts_at", "status")
    list_filter = ("status",)
    search_fields = ("lead__full_name", "project__name", "agent__username")
