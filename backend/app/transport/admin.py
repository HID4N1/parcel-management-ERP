from django.contrib import admin

from app.admin_support import DependentDeletionAdmin

from .models import Vehicle


@admin.register(Vehicle)
class VehicleAdmin(DependentDeletionAdmin, admin.ModelAdmin):
    list_display = ("registration_number", "is_active", "created_at", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("registration_number",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("registration_number", "id")

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_delete_permission(request, obj)
