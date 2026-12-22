from django.contrib import admin

from .models import AgentProfile, CommissionEntry, CommissionPolicy, Developer, DeveloperDocument, Partnership, PartnershipInventory, PartnershipProject, Referral


admin.site.register(AgentProfile)
admin.site.register(Developer)
admin.site.register(DeveloperDocument)
admin.site.register(Partnership)
admin.site.register(PartnershipProject)
admin.site.register(PartnershipInventory)


@admin.register(CommissionPolicy)
class CommissionPolicyAdmin(admin.ModelAdmin):
    list_display = ("name", "status", "created_by", "effective_from", "created_at")
    list_filter = ("status",)

    def get_readonly_fields(self, request, obj=None):
        fields = [
            "policy_document_reference",
            "legal_approval_reference",
            "financial_approval_reference",
            "created_at",
            "updated_at",
        ]
        if obj is not None:
            fields.append("created_by")
        return fields


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ("code", "agent_profile", "customer", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("code", "agent_profile__agent_code")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]


@admin.register(CommissionEntry)
class CommissionEntryAdmin(admin.ModelAdmin):
    list_display = ("agent_profile", "purchase", "partnership", "amount", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("agent_profile__agent_code", "reference")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]
