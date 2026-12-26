"""Inspection only: operational writes belong to the validated parcel workflow."""

from django.conf import settings
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.decorators import method_decorator
from django.utils.html import format_html
from django.views.decorators.http import require_GET

from .models import CashPayment, LabelIssuance, Parcel, ParcelEvent, ParcelImage
from .services import visible_parcels
from .views import ParcelPermission


class ReadOnlyMixin:
    actions = None

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ParcelRecordInline(ReadOnlyMixin, admin.TabularInline):
    extra = 0
    can_delete = False
    show_change_link = False

    def has_view_permission(self, request, obj=None):
        # The parent admin checks Django's parcel view permission and visibility.
        return ParcelPermission().has_permission(request, self)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(parcel__in=visible_parcels(request.user))


class CashPaymentInline(ParcelRecordInline):
    model = CashPayment
    fields = readonly_fields = (
        'amount', 'currency', 'collecting_agency', 'agency_snapshot',
        'collector', 'collector_name', 'collected_at',
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('collecting_agency', 'collector')


class LabelIssuanceInline(ParcelRecordInline):
    model = LabelIssuance
    fields = readonly_fields = ('id', 'actor', 'snapshot', 'created_at')
    ordering = ('-created_at', '-pk')

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('actor')


class ParcelEventInline(ParcelRecordInline):
    model = ParcelEvent
    fields = readonly_fields = ('kind', 'actor', 'actor_name', 'reason', 'before', 'after', 'created_at')
    ordering = ('-created_at', '-pk')

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('actor')


class ParcelImageInline(ParcelRecordInline):
    model = ParcelImage
    fields = readonly_fields = ('private_image', 'archived', 'uploaded_by', 'content_type', 'size', 'created_at')

    def get_queryset(self, request):
        return super().get_queryset(request).defer('content').select_related('uploaded_by')

    @admin.display(description='Photo privée')
    def private_image(self, obj):
        return format_html('<a href="{}">Voir la photo</a>', reverse('admin:shipments_parcel_image', args=[obj.pk]))


class PaymentStateFilter(admin.SimpleListFilter):
    title = 'paiement'
    parameter_name = 'payment_state'

    def lookups(self, request, model_admin):
        return (('PAID', 'Payé'), ('UNPAID', 'Non payé'))

    def queryset(self, request, queryset):
        if self.value() in ('PAID', 'UNPAID'):
            return queryset.filter(paid_at__isnull=self.value() == 'UNPAID')
        return queryset


@admin.register(Parcel)
class ParcelAdmin(ReadOnlyMixin, admin.ModelAdmin):
    list_display = (
        'tracking_number', 'sender_name', 'recipient_name', 'origin_agency',
        'destination_agency', 'current_agency', 'status', 'pricing_type',
        'final_amount', 'payment_state', 'label_issued', 'created_at',
    )
    search_fields = (
        'tracking_number', 'sender_snapshot__first_name', 'sender_snapshot__last_name',
        'sender_snapshot__phone', 'recipient_snapshot__first_name',
        'recipient_snapshot__last_name', 'recipient_snapshot__phone',
        'sender__first_name', 'sender__last_name', 'sender__phone',
        'recipient__first_name', 'recipient__last_name', 'recipient__phone',
    )
    list_filter = (
        'status', PaymentStateFilter, 'pricing_type', 'delivery_mode',
        ('registration_agency', admin.RelatedOnlyFieldListFilter),
        ('origin_agency', admin.RelatedOnlyFieldListFilter),
        ('destination_agency', admin.RelatedOnlyFieldListFilter),
        ('current_agency', admin.RelatedOnlyFieldListFilter),
        ('created_at', admin.DateFieldListFilter),
    )
    list_select_related = ('sender', 'recipient', 'registration_agency', 'origin_agency',
                           'destination_agency', 'current_agency', 'registered_by')
    ordering = ('-created_at', '-pk')
    list_per_page = 25
    show_full_result_count = False
    readonly_fields = tuple(field.name for field in Parcel._meta.fields) + ('application_workflow', 'payment_state', 'label_issued')
    fieldsets = (
        ('Identification', {'fields': ('tracking_number', 'status', 'application_workflow')}),
        ('Clients', {'fields': ('sender', 'sender_snapshot', 'recipient', 'recipient_snapshot')}),
        ('Parcours et localisation', {'fields': (
            'registration_agency', 'registration_snapshot', 'origin_agency', 'origin_snapshot',
            'destination_agency', 'destination_snapshot', 'current_agency', 'delivery_mode',
            'delivery_address', 'delivery_city', 'delivery_country', 'delivery_phone',
        )}),
        ('Contenu et photos', {'fields': ('description',), 'description': 'Photos privées, actives et archivées, ci-dessous.'}),
        ('Tarification', {'fields': ('pricing_type', 'actual_weight', 'billable_weight', 'total', 'currency', 'pricing_snapshot')}),
        ('Paiement', {'fields': ('payment_state', 'paid_at', 'financial_follow_up')}),
        ('Impression', {'fields': ('label_issued', 'label_issued_at')}),
        ('Audit', {'fields': ('id', 'registered_by', 'version', 'submission_key', 'submission_fingerprint', 'created_at', 'updated_at')}),
    )
    inlines = (ParcelImageInline, CashPaymentInline, LabelIssuanceInline, ParcelEventInline)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(pk__in=visible_parcels(request.user))

    def has_module_permission(self, request):
        return ParcelPermission().has_permission(request, self) and super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return (
            ParcelPermission().has_permission(request, self)
            and super().has_view_permission(request, obj)
            and (obj is None or visible_parcels(request.user).filter(pk=obj.pk).exists())
        )

    @admin.display(description='Expéditeur', ordering='sender_snapshot__last_name')
    def sender_name(self, obj):
        return self.client_name(obj.sender_snapshot)

    @admin.display(description='Destinataire', ordering='recipient_snapshot__last_name')
    def recipient_name(self, obj):
        return self.client_name(obj.recipient_snapshot)

    @staticmethod
    def client_name(snapshot):
        # Never render the entire client snapshot (which includes identity numbers).
        return ' '.join(str(snapshot.get(key, '')) for key in ('first_name', 'last_name')).strip() or '—'

    @admin.display(description='Montant final', ordering='total')
    def final_amount(self, obj):
        return f'{obj.total} {obj.currency}'

    @admin.display(description='Paiement', ordering='paid_at')
    def payment_state(self, obj):
        return 'Payé' if obj.paid_at else 'Non payé'

    @admin.display(description='Étiquette émise', boolean=True, ordering='label_issued_at')
    def label_issued(self, obj):
        return bool(obj.label_issued_at)

    @admin.display(description='Gestion du colis')
    def application_workflow(self, obj):
        return format_html(
            '<a href="{0}/admin/parcels?parcel={1}">Application Admin</a> · '
            '<a href="{0}/agent/parcels?parcel={1}">Application Agent</a>. '
            'Consultation uniquement ici. Enregistrement : parcours Agent. '
            'Modifications, paiement et impression : application. '
            'Annulation : Admin uniquement, avec motif ; paiement et historique conservés.',
            settings.FRONTEND_BASE_URL, obj.pk,
        )

    def get_urls(self):
        return [path('images/<uuid:image_id>/', self.admin_site.admin_view(self.private_image),
                     name='shipments_parcel_image')] + super().get_urls()

    @method_decorator(require_GET)
    def private_image(self, request, image_id):
        image = get_object_or_404(ParcelImage.objects.select_related('parcel'), pk=image_id, parcel__isnull=False)
        if not self.has_view_permission(request, image.parcel):
            raise PermissionDenied
        response = HttpResponse(bytes(image.content), content_type=image.content_type)
        response['Cache-Control'] = 'no-store, private'
        response['X-Content-Type-Options'] = 'nosniff'
        return response
