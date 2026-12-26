from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from app.admin_support import DependentDeletionAdmin, SuperuserGuardOverride, inactive_agency_override

from .models import User


class EmailUserCreationForm(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ("email", "first_name", "last_name", "role", "agency")

    def clean_agency(self):
        agency = self.cleaned_data.get("agency")
        if not getattr(self, "allow_inactive_agency", False) and agency and not agency.is_active and (not self.instance.pk or self.instance.agency_id != agency.pk):
            from django import forms
            raise forms.ValidationError("Agents cannot be assigned to an inactive agency.")
        return agency


class EmailUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = "__all__"

    clean_agency = EmailUserCreationForm.clean_agency


@admin.register(User)
class UserAdmin(SuperuserGuardOverride, DependentDeletionAdmin, BaseUserAdmin):
    business_override = staticmethod(inactive_agency_override)
    form = EmailUserChangeForm
    add_form = EmailUserCreationForm
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name", "phone")}),
        ("Assignment", {"fields": ("role", "agency")}),
        (
            "Permissions",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email", "usable_password", "password1", "password2",
                    "first_name", "last_name", "phone", "role", "agency",
                ),
            },
        ),
    )
    list_display = (
        "email", "first_name", "last_name", "phone", "role", "agency",
        "is_active", "is_staff",
    )
    list_filter = ("role", "agency", "is_active", "is_staff")
    search_fields = ("email", "first_name", "last_name", "phone", "agency__name")
    ordering = ("email",)
    autocomplete_fields = ("agency",)
    list_select_related = ("agency",)
