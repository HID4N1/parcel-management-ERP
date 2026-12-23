from django.contrib import admin

from .models import Agency


@admin.register(Agency)
class AgencyAdmin(admin.ModelAdmin):
    list_display = ("name", "adresse", "phone", "long", "lat")
    search_fields = ("name", "adresse", "phone")
    ordering = ("name",)
