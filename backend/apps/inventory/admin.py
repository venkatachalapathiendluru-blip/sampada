from django.contrib import admin

from .models import AllocationReservation, Plot, PropertyAllocation


@admin.register(Plot)
class PlotAdmin(admin.ModelAdmin):
    list_display = ("project", "plot_number", "dimensions", "area_sqft", "status", "is_public")
    list_filter = ("status", "is_public", "project")
    search_fields = ("plot_number", "project__name")


@admin.register(PropertyAllocation)
class PropertyAllocationAdmin(admin.ModelAdmin):
    list_display = ("project", "code", "label", "total_customer_price", "status", "is_public")
    list_filter = ("status", "is_public", "project", "cashback_plan")
    search_fields = ("code", "label", "project__name")


@admin.register(AllocationReservation)
class AllocationReservationAdmin(admin.ModelAdmin):
    list_display = ("allocation", "customer", "status", "expires_at", "created_at")
    list_filter = ("status",)
    search_fields = ("allocation__code", "customer__username")
