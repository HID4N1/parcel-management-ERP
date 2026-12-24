from django.contrib import admin

from .models import Agency


@admin.register(Agency)
class AgencyAdmin(admin.ModelAdmin):
    list_display = ("name", "country", "city", "phone", "is_hub", "is_partner", "is_active")
    list_filter = ("country", "is_hub", "is_partner", "is_active")
    search_fields = ("name", "city", "phone")
    ordering = ("name",)
    readonly_fields = ("name", "created_at", "updated_at")

    def has_delete_permission(self, request, obj=None):
        return False
