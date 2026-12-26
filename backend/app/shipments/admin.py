"""Superuser maintenance is separate from restricted application workflows."""

import hashlib
import uuid

from django import forms
from django.conf import settings
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db import models
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.decorators import method_decorator
from django.utils.html import format_html, format_html_join
from django.views.decorators.http import require_GET

from app.admin_support import DependentDeletionAdmin

from .models import CashPayment, LabelIssuance, Parcel, ParcelEvent, ParcelImage, TrackingCounter
from .services import visible_parcels
from .views import ParcelPermission


class SuperuserWriteMixin:
    def has_add_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_delete_permission(request, obj)


class ParcelRecordInline(admin.TabularInline):
    extra = 0
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        # The parent admin checks Django's parcel view permission and visibility.
        return request.user.is_superuser or ParcelPermission().has_permission(request, self)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs if request.user.is_superuser else qs.filter(parcel__in=visible_parcels(request.user))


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


class ParcelAdminForm(forms.ModelForm):
    # The application treats tracking as immutable. Only this admin form edits it.
    admin_tracking_number = forms.CharField(max_length=40, label='Tracking number')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial['admin_tracking_number'] = self.instance.tracking_number

    class Meta:
        model = Parcel
        fields = '__all__'

    def clean_admin_tracking_number(self):
        value = self.cleaned_data['admin_tracking_number']
        if Parcel.objects.filter(tracking_number=value).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('A parcel with this tracking number already exists.')
        self.instance.tracking_number = value
        return value


@admin.register(Parcel)
class ParcelAdmin(SuperuserWriteMixin, DependentDeletionAdmin, admin.ModelAdmin):
    form = ParcelAdminForm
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
    readonly_fields = ('id', 'submission_key', 'submission_fingerprint', 'created_at', 'updated_at',
                       'application_workflow', 'payment_state', 'label_issued', 'related_records')
    autocomplete_fields = ('sender', 'recipient', 'registration_agency', 'origin_agency',
                           'destination_agency', 'current_agency', 'registered_by')

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return self.readonly_fields
        return tuple(field.name for field in Parcel._meta.fields) + ('admin_tracking_number', 'application_workflow', 'payment_state', 'label_issued', 'related_records')

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser:
            raise PermissionDenied
        if not change:
            obj.submission_fingerprint = hashlib.sha256(uuid.uuid4().bytes).hexdigest()
        # Bypass only Parcel.save's immutable-tracking guard, after ModelForm
        # validation (including uniqueness/FKs). No domain services are changed.
        models.Model.save(obj)

    @admin.display(description="Tracking number")
    def admin_tracking_number(self, obj):
        return obj.tracking_number

    @admin.display(description="Related records")
    def related_records(self, obj):
        if not obj or not obj.pk:
            return "Save the parcel first, then manage its related records."
        return format_html_join(" · ", '<a href="{}?parcel__id__exact={}">{}</a> (<a href="{}?parcel={}">Add</a>)', (
            (reverse(f"admin:shipments_{model._meta.model_name}_changelist"), obj.pk, model._meta.verbose_name_plural,
             reverse(f"admin:shipments_{model._meta.model_name}_add"), obj.pk)
            for model in (ParcelImage, CashPayment, LabelIssuance, ParcelEvent)
        ))

    fieldsets = (
        ('Identification', {'fields': ('admin_tracking_number', 'status', 'application_workflow')}),
        ('Clients', {'fields': ('sender', 'sender_snapshot', 'recipient', 'recipient_snapshot')}),
        ('Parcours et localisation', {'fields': (
            'registration_agency', 'registration_snapshot', 'origin_agency', 'origin_snapshot',
            'destination_agency', 'destination_snapshot', 'current_agency', 'delivery_mode',
            'delivery_address', 'delivery_city', 'delivery_country', 'delivery_phone',
        )}),
        ('Contenu et photos', {'fields': ('description', 'related_records'), 'description': 'Photos et historique ci-dessous : ouvrir le lien de modification pour créer, modifier ou supprimer les enregistrements liés.'}),
        ('Tarification', {'fields': ('pricing_type', 'actual_weight', 'billable_weight', 'total', 'currency', 'pricing_snapshot')}),
        ('Paiement', {'fields': ('payment_state', 'paid_at', 'financial_follow_up')}),
        ('Impression', {'fields': ('label_issued', 'label_issued_at')}),
        ('Audit', {'fields': ('id', 'registered_by', 'version', 'submission_key', 'submission_fingerprint', 'created_at', 'updated_at')}),
    )
    inlines = (ParcelImageInline, CashPaymentInline, LabelIssuanceInline, ParcelEventInline)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs if request.user.is_superuser else qs.filter(pk__in=visible_parcels(request.user))

    def has_module_permission(self, request):
        return (request.user.is_superuser or ParcelPermission().has_permission(request, self)) and super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return (
            (request.user.is_superuser or ParcelPermission().has_permission(request, self))
            and super().has_view_permission(request, obj)
            and (request.user.is_superuser or obj is None or visible_parcels(request.user).filter(pk=obj.pk).exists())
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
            'Administration directe réservée aux superutilisateurs. '
            'Les règles de paiement, impression et annulation de l’application restent inchangées.',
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
        response['Content-Disposition'] = 'attachment'
        return response


class ParcelRelatedAdmin(SuperuserWriteMixin, DependentDeletionAdmin, admin.ModelAdmin):
    list_per_page = 25
    show_full_result_count = False
    autocomplete_fields = ('parcel',)
    ordering = ('-created_at', '-pk')
    readonly_fields = ('created_at',)
    search_fields = ('parcel__tracking_number',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs if request.user.is_superuser else qs.filter(parcel__in=visible_parcels(request.user))

    def has_view_permission(self, request, obj=None):
        return super().has_view_permission(request, obj) and (
            request.user.is_superuser or (
                ParcelPermission().has_permission(request, self)
                and (obj is None or visible_parcels(request.user).filter(pk=obj.parcel_id).exists())
            )
        )


@admin.register(CashPayment)
class CashPaymentAdmin(ParcelRelatedAdmin):
    list_display = ('parcel', 'amount', 'currency', 'collecting_agency', 'collector', 'collected_at')
    list_select_related = ('parcel', 'collecting_agency', 'collector')
    list_filter = ('currency', 'collecting_agency', 'collected_at')
    search_fields = ('parcel__tracking_number', 'collector__email', 'collector_name')
    autocomplete_fields = ('parcel', 'collecting_agency', 'collector')
    readonly_fields = ('collected_at',)
    ordering = ('-collected_at', '-pk')
    fieldsets = (
        ('Payment', {'fields': ('parcel', 'amount', 'currency')}),
        ('Collection', {'fields': ('collecting_agency', 'agency_snapshot', 'collector', 'collector_name', 'collected_at')}),
    )


@admin.register(ParcelEvent)
class ParcelEventAdmin(ParcelRelatedAdmin):
    list_display = ('parcel', 'kind', 'actor', 'reason', 'created_at')
    list_select_related = ('parcel', 'actor')
    list_filter = ('kind', 'created_at')
    search_fields = ('parcel__tracking_number', 'actor__email', 'actor_name', 'reason')
    autocomplete_fields = ('parcel', 'actor')
    fieldsets = (
        ('Event', {'fields': ('parcel', 'kind', 'reason', 'actor', 'actor_name')}),
        ('History', {'fields': ('before', 'after', 'created_at')}),
    )


@admin.register(LabelIssuance)
class LabelIssuanceAdmin(ParcelRelatedAdmin):
    list_display = ('id', 'parcel', 'actor', 'created_at')
    list_select_related = ('parcel', 'actor')
    list_filter = ('created_at',)
    autocomplete_fields = ('parcel', 'actor')
    readonly_fields = ('id', 'created_at')


class ParcelImageAdminForm(forms.ModelForm):
    upload = forms.ImageField(required=False, help_text='Private image stored in the database. Required on creation.')

    class Meta:
        model = ParcelImage
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in ('content_type', 'size'):
            self.fields[field].required = False

    def clean(self):
        cleaned = super().clean()
        upload = cleaned.get('upload')
        if not self.instance.pk or self.instance._state.adding:
            if not upload:
                self.add_error('upload', 'An image is required.')
        if upload:
            self.instance.content = upload.read()
            cleaned['content_type'] = upload.content_type
            cleaned['size'] = upload.size
        else:
            for field in ('content_type', 'size'):
                if cleaned.get(field) in (None, ''):
                    self.add_error(field, 'This field is required.')
        return cleaned


@admin.register(ParcelImage)
class ParcelImageAdmin(ParcelRelatedAdmin):
    form = ParcelImageAdminForm
    list_display = ('id', 'parcel', 'uploaded_by', 'archived', 'content_type', 'size', 'created_at')
    list_select_related = ('parcel', 'uploaded_by')
    list_filter = ('archived', 'content_type', 'created_at')
    autocomplete_fields = ('parcel', 'uploaded_by')
    readonly_fields = ('id', 'created_at', 'private_image')
    fields = ('id', 'parcel', 'uploaded_by', 'archived', 'upload', 'private_image', 'content_type', 'size', 'created_at')

    def get_queryset(self, request):
        return super().get_queryset(request).defer('content')

    @admin.display(description='Private image')
    def private_image(self, obj):
        if not obj or obj._state.adding:
            return '—'
        return format_html('<a href="{}">View private image</a>', reverse('admin:shipments_parcelimage_content', args=[obj.pk]))

    def get_urls(self):
        return [path('<uuid:image_id>/content/', self.admin_site.admin_view(self.content_view),
                     name='shipments_parcelimage_content')] + super().get_urls()

    @method_decorator(require_GET)
    def content_view(self, request, image_id):
        obj = get_object_or_404(self.get_queryset(request), pk=image_id)
        if not self.has_view_permission(request, obj):
            raise PermissionDenied
        response = HttpResponse(bytes(obj.content), content_type=obj.content_type)
        response['Cache-Control'] = 'no-store, private'
        response['X-Content-Type-Options'] = 'nosniff'
        # Even manually edited metadata must not turn private evidence into HTML.
        response['Content-Disposition'] = 'attachment'
        return response


@admin.register(TrackingCounter)
class TrackingCounterAdmin(SuperuserWriteMixin, DependentDeletionAdmin, admin.ModelAdmin):
    list_display = ('prefix', 'day', 'sequence')
    search_fields = ('prefix',)
    list_filter = ('day',)
    ordering = ('-day', 'prefix')
