import io
import warnings
from datetime import timedelta
from decimal import Decimal

from PIL import Image, ImageOps, UnidentifiedImageError
from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.utils import timezone
from rest_framework import permissions, serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from app.agencies.models import Agency
from app.billing.models import PricingConfiguration
from app.billing.serializers import PricingPreviewSerializer, StrictDecimalField
from app.users.permissions import IsAgent
from .models import Parcel, ParcelImage, CashPayment, LabelIssuance
from .serializers import ParcelInputSerializer, ParcelSerializer, ParcelListSerializer, ParcelImageSerializer
from .services import (Conflict, visible_parcels, can_edit, can_collect, quote, quote_response, confirmed_quote,
    agency_snapshot, next_tracking, checked_images, fingerprint, parcel_before, apply_details, event, actor_name, revised_forfait_quote, finalize_price, collect_cash)


class ParcelPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.is_active and (
            request.user.role == 'ADMIN' or IsAgent().has_permission(request, view)))


class ParcelAPI(APIView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        from collections.abc import Mapping
        if request.method in ("POST", "PATCH", "PUT") and not isinstance(request.data, Mapping):
            raise ValidationError("Envoyez un objet JSON ou un formulaire multipart.")

    permission_classes = [ParcelPermission]

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response['Cache-Control'] = 'no-store, private'
        response['X-Content-Type-Options'] = 'nosniff'
        return response

    def parcel(self, request, pk, lock=False):
        queryset = visible_parcels(request.user)
        if lock:
            queryset = queryset.select_for_update()
        return get_object_or_404(queryset, pk=pk)

    def details(self, request, parcel):
        return ParcelSerializer(parcel, context={'request': request}).data

    def version(self, request, parcel):
        if type(request.data.get('version')) is not int or request.data['version'] != parcel.version:
            raise Conflict('Le colis a changé. Rechargez sa fiche avant de confirmer.')

    def stale_quote(self, result):
        return Response({'error': {'code': 'quote_changed', 'message': 'Confirmez le devis actualisé.',
                                  'details': quote_response(result)}}, status=409)


class ParcelOptionsView(ParcelAPI):
    def get(self, request):
        fields = ('id', 'name', 'city', 'country', 'is_hub')
        return Response({'agencies': list(Agency.objects.filter(is_active=True).order_by('city', 'id').values(*fields)),
            'registration_agency': agency_snapshot(request.user.agency) if request.user.role == 'AGENT' else None,
            'is_hub': request.user.role == 'AGENT' and request.user.agency.is_hub,
            'image_max_bytes': settings.PARCEL_IMAGE_MAX_BYTES, 'image_max_count': settings.PARCEL_IMAGE_MAX_COUNT})


class ParcelQuoteView(ParcelAPI):
    def post(self, request):
        serializer = PricingPreviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(quote_response(quote(PricingConfiguration.objects.get(pk=1), serializer.validated_data, request.user)))


class ParcelPagination(PageNumberPagination):
    page_size = 20


class ParcelListCreateView(ParcelAPI):
    def get(self, request):
        qs = visible_parcels(request.user)
        for term in request.query_params.get('search', '').split():
            qs = qs.filter(Q(tracking_number__icontains=term) | Q(sender_snapshot__first_name__icontains=term) |
                Q(sender_snapshot__last_name__icontains=term) | Q(sender_snapshot__phone__icontains=term) |
                Q(recipient_snapshot__first_name__icontains=term) | Q(recipient_snapshot__last_name__icontains=term) |
                Q(recipient_snapshot__phone__icontains=term))
        for key in ('status', 'delivery_mode'):
            if request.query_params.get(key):
                qs = qs.filter(**{key: request.query_params[key]})
        if request.query_params.get('payment') in ('PAID', 'UNPAID'):
            qs = qs.filter(paid_at__isnull=request.query_params['payment'] == 'UNPAID')
        paginator = ParcelPagination()
        return paginator.get_paginated_response(ParcelListSerializer(paginator.paginate_queryset(qs, request), many=True).data)

    @transaction.atomic
    def post(self, request):
        if not IsAgent().has_permission(request, self):
            raise PermissionDenied('Seuls les Agents enregistrent les colis.')
        # Also serializes creation of the first shared city/day counter on PostgreSQL.
        configuration = PricingConfiguration.objects.select_for_update().get(pk=1)
        key = request.data.get('submission_key')
        import uuid
        try:
            key = uuid.UUID(str(key))
        except ValueError:
            raise ValidationError({'submission_key': 'Identifiant de soumission requis.'})
        previous = Parcel.objects.filter(submission_key=key).first()
        if previous:
            if previous.registered_by_id != request.user.pk or previous.submission_fingerprint != fingerprint(request.data):
                raise Conflict('Identifiant de soumission déjà utilisé.')
            return Response(self.details(request, previous))
        serializer = ParcelInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        registration = Agency.objects.select_for_update().get(pk=request.user.agency_id)
        if not registration.is_active:
            raise PermissionDenied('Agence désactivée.')
        if registration.is_hub:
            if 'origin_agency' not in data:
                raise ValidationError({'origin_agency': 'Sélectionnez l’agence d’origine.'})
            origin = data['origin_agency']
        else:
            origin = registration
            if data.get('origin_agency', registration).pk != registration.pk:
                raise ValidationError({'origin_agency': 'L’origine est votre agence.'})
        revised = revised_forfait_quote(configuration, data, request.user)
        if revised:
            return self.stale_quote(revised)
        result = quote(configuration, data, request.user)
        if not confirmed_quote(result, data.get('quote_token')):
            return self.stale_quote(result)
        result = finalize_price(result, data, request.user)
        if data['payment_choice'] == 'PAID':
            if data.get('expected_total') != Decimal(result['final_amount']):
                raise ValidationError({'expected_total': 'Validez le paiement en espèces du montant final exact.'})
        elif 'expected_total' in data:
            raise ValidationError({'payment_choice': 'Un colis non payé ne peut pas déclarer un encaissement.'})
        images = checked_images(data, request.user)
        parcel = Parcel(tracking_number=next_tracking(origin), submission_key=key,
            submission_fingerprint=fingerprint(request.data), registration_agency=registration, registered_by=request.user,
            origin_agency=origin, current_agency=registration, registration_snapshot=agency_snapshot(registration),
            origin_snapshot=agency_snapshot(origin))
        apply_details(parcel, data, result)
        parcel.save()
        ParcelImage.objects.filter(pk__in=[image.pk for image in images]).update(parcel=parcel)
        event(parcel, request.user, 'REGISTERED', after=parcel_before(parcel))
        event(parcel, request.user, 'PRICE_FINALIZED', after=result, reason=result['finalization']['reason'])
        if data['payment_choice'] == 'PAID':
            collect_cash(parcel, request.user, registration)
        return Response(self.details(request, parcel), status=201)


class ParcelDetailView(ParcelAPI):
    def get(self, request, pk):
        return Response(self.details(request, self.parcel(request, pk)))

    @transaction.atomic
    def patch(self, request, pk):
        configuration = PricingConfiguration.objects.select_for_update().get(pk=1)
        parcel = self.parcel(request, pk, lock=True)
        if not can_edit(request.user, parcel):
            raise PermissionDenied('Modification interdite : agence d’enregistrement, étiquette émise ou annulation.')
        self.version(request, parcel)
        serializer = ParcelInputSerializer(data=request.data, context={"parcel": parcel})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if 'origin_agency' in data and data['origin_agency'].pk != parcel.origin_agency_id:
            raise ValidationError({'origin_agency': 'L’origine historique est immuable.'})
        reason = data.get('reason', '').strip()
        if request.user.role == 'ADMIN' and not reason:
            raise ValidationError({'reason': 'Un motif est obligatoire pour une modification Admin.'})
        old_inputs = {'pricing_type': parcel.pricing_type, 'delivery_mode': parcel.delivery_mode,
                      'actual_weight': parcel.actual_weight} if parcel.pricing_type == 'STANDARD' else {
            'pricing_type': parcel.pricing_type, 'delivery_mode': parcel.delivery_mode, 'manual_amount': Decimal(parcel.pricing_snapshot.get('manual_amount', str(parcel.total)))}
        from .services import pricing_input
        changed = pricing_input(data) != old_inputs
        price_fields = ('sender', 'recipient', 'destination_agency', 'delivery_address', 'delivery_city', 'delivery_country', 'delivery_phone')
        affects_price = changed or any(data[key].pk != getattr(parcel, f'{key}_id') if key in ('sender', 'recipient', 'destination_agency')
            else data[key] != getattr(parcel, key) for key in price_fields)
        reopening = 'price_action' in data or 'final_amount' in data or 'adjustment_reason' in data
        if parcel.paid_at and (affects_price or reopening):
            raise PermissionDenied('Paiement encaissé : prix, clients, parcours et livraison verrouillés, y compris pour Admin.')
        result = None
        if affects_price or reopening:
            if 'price_action' not in data:
                raise ValidationError({'price_action': 'Rouvrez Prix et paiement pour confirmer le prix avant cet enregistrement.'})
            revised = revised_forfait_quote(configuration, data, request.user)
            if revised:
                return self.stale_quote(revised)
            result = quote(configuration, data, request.user)
            if not confirmed_quote(result, data.get('quote_token')):
                return self.stale_quote(result)
            result = finalize_price(result, data, request.user)
        images = checked_images(data, request.user, parcel)
        before = parcel_before(parcel)
        apply_details(parcel, data, result)
        parcel.version += 1
        parcel.save()
        # Keep removed attached evidence; it is detached from the UI, retained in the event.
        removed = parcel.images.exclude(pk__in=data['image_ids'])
        # Removed evidence is retained as attached records, with a separate archived flag.
        removed.update(archived=True)
        ParcelImage.objects.filter(pk__in=[image.pk for image in images]).update(parcel=parcel, archived=False)
        event(parcel, request.user, 'UPDATED', before=before, after=parcel_before(parcel), reason=reason)
        if result:
            event(parcel, request.user, 'PRICE_FINALIZED', after=result, reason=result['finalization']['reason'])
        return Response(self.details(request, parcel))


class CollectView(ParcelAPI):
    @transaction.atomic
    def post(self, request, pk):
        parcel = self.parcel(request, pk, lock=True)
        if not can_collect(request.user, parcel):
            raise PermissionDenied('Encaissement interdit, colis annulé ou paiement déjà enregistré.')
        if set(request.data) - {'version', 'expected_total', 'collecting_agency'}:
            raise ValidationError('Champs d’encaissement non autorisés.')
        self.version(request, parcel)
        if request.data.get('expected_total') != str(parcel.total):
            raise Conflict('Le montant a changé. Confirmez le montant actuel.')
        agency = request.user.agency if request.user.role == 'AGENT' else get_object_or_404(
            Agency, pk=request.data.get('collecting_agency'), is_active=True)
        collect_cash(parcel, request.user, agency)
        return Response(self.details(request, parcel))


class CancelView(ParcelAPI):
    @transaction.atomic
    def post(self, request, pk):
        if request.user.role != 'ADMIN':
            raise PermissionDenied('Seul Admin peut annuler.')
        parcel = self.parcel(request, pk, lock=True)
        self.version(request, parcel)
        reason = serializers.CharField(max_length=1000).run_validation(request.data.get('reason', ''))
        if not reason or len(reason) > 1000:
            raise ValidationError({'reason': 'Un motif de 1 à 1000 caractères est obligatoire.'})
        if parcel.status == 'CANCELLED':
            raise Conflict('Colis déjà annulé.')
        before = {'status': parcel.status}
        parcel.status = 'CANCELLED'
        parcel.financial_follow_up = bool(parcel.paid_at)
        parcel.version += 1
        parcel.save()
        event(parcel, request.user, 'CANCELLED', before=before,
              after={'status': parcel.status, 'financial_follow_up': parcel.financial_follow_up}, reason=reason)
        return Response(self.details(request, parcel))


class ImageUploadView(ParcelAPI):
    parser_classes = [MultiPartParser]

    @transaction.atomic
    def post(self, request):
        # Lock the uploader to enforce temporary upload quotas even for parallel requests.
        from app.users.models import User
        User.objects.select_for_update().get(pk=request.user.pk)
        file = request.FILES.get('file')
        if not file or file.size > settings.PARCEL_IMAGE_MAX_BYTES:
            raise ValidationError({'file': f'Image requise, maximum {settings.PARCEL_IMAGE_MAX_BYTES // 1048576} Mo.'})
        cutoff = timezone.now() - timedelta(hours=settings.PARCEL_TEMP_UPLOAD_HOURS)
        ParcelImage.objects.filter(uploaded_by=request.user, parcel__isnull=True, created_at__lt=cutoff).delete()
        if ParcelImage.objects.filter(uploaded_by=request.user, parcel__isnull=True).count() >= settings.PARCEL_TEMP_UPLOAD_MAX_COUNT:
            raise ValidationError({'file': 'Trop de dépôts temporaires. Retirez les images inutilisées.'})
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('error', Image.DecompressionBombWarning)
                image = Image.open(file)
                if image.format not in ('JPEG', 'PNG', 'WEBP') or image.width * image.height > settings.PARCEL_IMAGE_MAX_PIXELS:
                    raise ValueError()
                image.verify()
                file.seek(0)
                image = ImageOps.exif_transpose(Image.open(file)).convert('RGB')
                output = io.BytesIO()
                image.save(output, format='JPEG', quality=90)
                content = output.getvalue()
                if len(content) > settings.PARCEL_IMAGE_MAX_BYTES:
                    raise ValueError()
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning):
            raise ValidationError({'file': 'Contenu invalide. Utilisez une image JPEG, PNG ou WebP de dimensions autorisées.'})
        image = ParcelImage.objects.create(uploaded_by=request.user, content=content, content_type='image/jpeg', size=len(content))
        return Response(ParcelImageSerializer(image).data, status=201)


class ImageDetailView(ParcelAPI):
    def get(self, request, pk):
        image = get_object_or_404(ParcelImage, pk=pk)
        if image.parcel_id:
            if not visible_parcels(request.user).filter(pk=image.parcel_id).exists():
                raise PermissionDenied('Image privée.')
        elif image.uploaded_by_id != request.user.pk:
            raise PermissionDenied('Image privée.')
        return HttpResponse(bytes(image.content), content_type=image.content_type)

    @transaction.atomic
    def delete(self, request, pk):
        image = get_object_or_404(ParcelImage.objects.select_for_update(), pk=pk, uploaded_by=request.user, parcel__isnull=True)
        image.delete()
        return Response(status=204)


class IssueLabelView(ParcelAPI):
    @transaction.atomic
    def post(self, request, pk):
        parcel = self.parcel(request, pk, lock=True)
        self.version(request, parcel)
        if parcel.status == 'CANCELLED':
            raise PermissionDenied('Colis annulé.')
        from .labels import label_snapshot
        label = LabelIssuance.objects.create(parcel=parcel, actor=request.user, snapshot=label_snapshot(parcel))
        reprint = bool(parcel.label_issued_at)
        parcel.label_issued_at = parcel.label_issued_at or label.created_at
        parcel.version += 1
        parcel.save()
        event(parcel, request.user, 'LABEL_REISSUED' if reprint else 'LABEL_ISSUED', after={
            'label_id': str(label.pk), 'payment_state': label.snapshot['payment_state'], 'issued_at': label.created_at.isoformat()})
        return Response({'parcel': self.details(request, parcel), 'url': f'/api/v1/parcels/{pk}/labels/{label.pk}/'}, status=201)


class LabelView(ParcelAPI):
    def get(self, request, pk, label_id):
        parcel = self.parcel(request, pk)
        label = get_object_or_404(LabelIssuance, pk=label_id, parcel=parcel)
        from .labels import label_codes
        html = render_to_string('shipments/label.html', {'label': label, 's': label.snapshot, 'parcel_url': f'/{request.user.role.lower()}/parcels?parcel={pk}', **label_codes(label.snapshot['tracking_number'])})
        response = HttpResponse(html)
        response['Content-Security-Policy'] = "default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'"
        return response
