from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import CustomerProfile, User

admin.site.register(User, BaseUserAdmin)


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "public_id", "verification_status", "suspended", "created_at")
    list_filter = ("verification_status", "suspended")
    search_fields = ("user__username", "user__email", "user__phone", "referral_code")
    readonly_fields = ("public_id", "created_at", "updated_at")
