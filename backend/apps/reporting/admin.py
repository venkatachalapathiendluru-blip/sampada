from django.contrib import admin

from .models import AccountStatement, FinancialLedgerEntry, ReconciliationRecord


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]


@admin.register(AccountStatement)
class AccountStatementAdmin(ReadOnlyAdmin):
    list_display = ("public_id", "customer", "period_start", "period_end", "status")
    list_filter = ("status",)
    search_fields = ("public_id", "customer__username")


@admin.register(ReconciliationRecord)
class ReconciliationRecordAdmin(ReadOnlyAdmin):
    list_display = ("reference", "kind", "amount", "status", "created_at")
    list_filter = ("status", "kind")
    search_fields = ("reference",)


@admin.register(FinancialLedgerEntry)
class FinancialLedgerEntryAdmin(ReadOnlyAdmin):
    list_display = ("entry_date", "kind", "project", "amount", "reference", "is_reconciled")
    list_filter = ("kind", "is_reconciled")
    search_fields = ("reference", "description")
