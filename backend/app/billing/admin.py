from django.contrib import admin

from app.admin_support import DependentDeletionAdmin
from .models import PricingConfiguration


@admin.register(PricingConfiguration)
class PricingConfigurationAdmin(DependentDeletionAdmin, admin.ModelAdmin):
    list_display = ('id', 'revision', 'pickup_rate', 'home_delivery_rate', 'updated_at', 'updated_by')
    list_select_related = ('updated_by',)
    search_fields = ('updated_by__email',)
    list_filter = ('updated_at',)
    ordering = ('id',)
    autocomplete_fields = ('updated_by',)
    readonly_fields = ('id',)
    fieldsets = (
        ('Rates', {'fields': ('pickup_rate', 'home_delivery_rate', 'weight_tolerance')}),
        ('Minimums', {'fields': ('minimum_billable_weight', 'minimum_standard_price', 'minimum_forfait_price')}),
        ('Revision', {'fields': ('id', 'revision', 'updated_at', 'updated_by'),
                      'description': 'The database permits only one configuration, with ID 1.'}),
    )

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not PricingConfiguration.objects.exists()

    def save_model(self, request, obj, form, change):
        if not change:
            obj.pk = 1  # Recreating after deletion must not use the next auto-increment ID.
        super().save_model(request, obj, form, change)
