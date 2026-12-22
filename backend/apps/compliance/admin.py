from django.contrib import admin

from .models import ApprovalRecord, AuditNote, CashbackPlan


@admin.register(ApprovalRecord)
class ApprovalRecordAdmin(admin.ModelAdmin):
    list_display = (
        "approval_type",
        "approver",
        "record_creator",
        "reference",
        "approved_at",
        "cashback_plan",
        "commission_policy",
    )
    list_filter = ("approval_type",)
    search_fields = ("reference", "approver__username")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]


@admin.register(CashbackPlan)
class CashbackPlanAdmin(admin.ModelAdmin):
    list_display = ("name", "version", "status", "created_by", "duration_months", "created_at")
    list_filter = ("status",)
    search_fields = ("name",)
    readonly_fields = ("family_id", "version", "supersedes", "created_at", "updated_at")

    def get_readonly_fields(self, request, obj=None):
        fields = list(self.readonly_fields)
        if obj is not None:
            fields.extend(
                field.name
                for field in self.model._meta.fields
                if field.name not in fields and field.name not in ("id", "pk")
            )
        fields.extend(["legal_approval_reference", "financial_approval_reference"])
        return fields

    def has_delete_permission(self, request, obj=None):
        if obj is None:
            return False
        return obj.status == CashbackPlan.Status.DRAFT and not ApprovalRecord.objects.filter(
            cashback_plan=obj
        ).exists()


admin.site.register(AuditNote)
