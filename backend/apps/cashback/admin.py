from django.contrib import admin

from .models import (
    CashbackApproval,
    CashbackDisbursement,
    CashbackFundingAllocation,
    CashbackInstalment,
    CashbackSchedule,
)


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]


@admin.register(CashbackSchedule)
class CashbackScheduleAdmin(ReadOnlyAdmin):
    list_display = ("public_id", "purchase", "total_amount", "instalment_count", "status", "start_date")
    list_filter = ("status",)
    search_fields = ("public_id", "purchase__public_id")


@admin.register(CashbackInstalment)
class CashbackInstalmentAdmin(ReadOnlyAdmin):
    list_display = ("id", "schedule", "number", "due_date", "amount", "status", "paid_at")
    list_filter = ("status",)
    search_fields = ("schedule__public_id",)


@admin.register(CashbackApproval)
class CashbackApprovalAdmin(ReadOnlyAdmin):
    list_display = ("instalment", "approver", "approved_at", "reference")


@admin.register(CashbackDisbursement)
class CashbackDisbursementAdmin(ReadOnlyAdmin):
    list_display = ("instalment", "amount", "reference", "recorded_by", "recorded_at")


@admin.register(CashbackFundingAllocation)
class CashbackFundingAllocationAdmin(ReadOnlyAdmin):
    list_display = ("plan", "legal_entity", "approved_amount", "actual_funded_amount", "allocated_amount", "status")
    list_filter = ("status",)
