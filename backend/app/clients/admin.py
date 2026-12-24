from django import forms
from django.contrib import admin

from app.agencies.countries import COUNTRY_CODES
from app.agencies.country_names_fr import COUNTRY_NAMES_FR

from .models import Client


def country_label(code):
    return COUNTRY_NAMES_FR.get(code, code)


COUNTRY_CHOICES = [
    ("", "---------"),
    *((code, country_label(code)) for code in sorted(COUNTRY_CODES, key=lambda code: country_label(code).casefold())),
]


class ClientAdminForm(forms.ModelForm):
    country = forms.ChoiceField(choices=COUNTRY_CHOICES, required=False, label="Pays")

    class Meta:
        model = Client
        fields = "__all__"


class CountryFilter(admin.SimpleListFilter):
    title = "pays"
    parameter_name = "country"

    def lookups(self, request, model_admin):
        codes = model_admin.get_queryset(request).exclude(country="").values_list("country", flat=True).distinct()
        return sorted(((code, country_label(code)) for code in codes), key=lambda item: item[1].casefold())

    def queryset(self, request, queryset):
        return queryset.filter(country=self.value()) if self.value() else queryset


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    form = ClientAdminForm
    list_display = ("name", "phone", "city", "country_name", "created_by", "created_at")
    search_fields = ("first_name", "last_name", "phone", "identity_number")
    list_filter = (CountryFilter, ("created_at", admin.DateFieldListFilter))
    ordering = ("-created_at", "-pk")
    list_per_page = 25
    list_select_related = ("created_by",)
    readonly_fields = ("created_by", "created_at", "updated_at")
    fieldsets = (
        ("Identité", {"fields": ("first_name", "last_name", "identity_number")}),
        ("Contact et localisation", {"fields": ("phone", "address", "city", "country")}),
        ("Audit", {"fields": ("created_by", "created_at", "updated_at")}),
    )

    @admin.display(description="Nom", ordering="last_name")
    def name(self, obj):
        return str(obj)

    @admin.display(description="Pays", ordering="country")
    def country_name(self, obj):
        return country_label(obj.country) if obj.country else "—"

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        return False

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions
