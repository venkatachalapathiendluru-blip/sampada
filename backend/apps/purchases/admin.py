from django.contrib import admin

from .models import (
    CustomerPurchase,
    PurchaseAgreement,
    PurchaseApplication,
    PurchaseDocument,
    PurchasePayment,
    PurchasePaymentReceipt,
)


@admin.register(PurchaseApplication)
class PurchaseApplicationAdmin(admin.ModelAdmin):
    list_display = ("public_id", "customer", "project", "plan", "amount", "status", "source", "created_at")
    list_filter = ("status", "source")
    search_fields = ("public_id", "customer__username", "project__name")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]


@admin.register(CustomerPurchase)
class CustomerPurchaseAdmin(admin.ModelAdmin):
    list_display = ("public_id", "customer", "project", "purchase_amount", "status", "approved_at")
    list_filter = ("status",)
    search_fields = ("public_id", "customer__username", "project__name")
    readonly_fields = [field.name for field in CustomerPurchase._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PurchaseAgreement)
class PurchaseAgreementAdmin(admin.ModelAdmin):
    list_display = ("reference", "purchase", "signed_at", "is_verified")
    list_filter = ("is_verified",)
    search_fields = ("reference",)


@admin.register(PurchaseDocument)
class PurchaseDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "document_type", "purchase", "application", "is_verified", "created_at")
    list_filter = ("document_type", "is_verified")
    search_fields = ("title",)
    readonly_fields = ("is_verified", "created_at", "updated_at")


@admin.register(PurchasePayment)
class PurchasePaymentAdmin(admin.ModelAdmin):
    list_display = (
        "public_id",
        "purchase",
        "amount",
        "status",
        "submitted_by",
        "verified_by",
        "created_at",
    )
    list_filter = ("status",)
    search_fields = ("public_id", "reference", "purchase__public_id")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]


@admin.register(PurchasePaymentReceipt)
class PurchasePaymentReceiptAdmin(admin.ModelAdmin):
    list_display = ("payment", "reference", "is_verified", "uploaded_by", "created_at")
    list_filter = ("is_verified",)
    search_fields = ("reference", "payment__public_id")
    readonly_fields = ("created_at", "updated_at")
