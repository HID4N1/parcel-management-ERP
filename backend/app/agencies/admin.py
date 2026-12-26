from django.contrib import admin

from app.admin_support import DependentDeletionAdmin, SuperuserGuardOverride, agency_name_override

from .models import Agency


@admin.register(Agency)
class AgencyAdmin(SuperuserGuardOverride, DependentDeletionAdmin, admin.ModelAdmin):
    business_override = staticmethod(agency_name_override)
    list_display = ("name", "country", "city", "phone", "is_hub", "is_partner", "is_active")
    list_filter = ("country", "is_hub", "is_partner", "is_active")
    search_fields = ("name", "city", "phone")
    ordering = ("name",)
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Agency", {"fields": ("name", "country", "city", "address", "phone")}),
        ("Coordinates", {"fields": ("lat", "long")}),
        ("Operations", {"fields": ("is_hub", "is_partner", "is_active")}),
        ("Dates", {"fields": ("created_at", "updated_at")}),
    )

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        return fields if request.user.is_superuser else ("name", *fields)

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_delete_permission(request, obj)
