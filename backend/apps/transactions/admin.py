from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError
from .models import Booking, PaymentRecord
from .services import verify_payment
@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
 list_display=("id","customer","plot","status","created_at"); list_filter=("status",)
@admin.register(PaymentRecord)
class PaymentRecordAdmin(admin.ModelAdmin):
 list_display=("id","booking","amount","currency","status","created_by","verified_by","created_at"); list_filter=("status","payment_mode"); search_fields=("reference","created_by__username","verified_by__username")
 actions=["verify_selected"]
 def has_add_permission(self, request): return False
 def get_readonly_fields(self, request, obj=None): return [field.name for field in self.model._meta.fields]
 def delete_model(self, request, obj):
  if obj.status != PaymentRecord.Status.RECORDED:
   raise PermissionDenied("Only RECORDED payments may be deleted through admin.")
  super().delete_model(request, obj)
 def delete_queryset(self, request, queryset):
  if queryset.exclude(status=PaymentRecord.Status.RECORDED).exists():
   raise PermissionDenied("Only RECORDED payments may be deleted through admin.")
  super().delete_queryset(request, queryset)
 @admin.action(description="Verify selected payments (service-controlled)")
 def verify_selected(self, request, queryset):
  success=0; failures=[]
  for payment in queryset:
   try:
    verify_payment(actor=request.user, payment=payment)
    success+=1
   except (PermissionDenied, ValidationError) as exc:
    failures.append(f"#{payment.pk}: {exc}")
  if success:
   self.message_user(request, f"Verified {success} payment(s) through the controlled service.", messages.SUCCESS)
  if failures:
   self.message_user(request, "Rejected: " + "; ".join(failures), messages.ERROR)
