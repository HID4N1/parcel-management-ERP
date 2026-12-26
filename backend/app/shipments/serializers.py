from decimal import Decimal

from rest_framework import serializers
from app.agencies.countries import COUNTRY_CODES
from app.agencies.models import Agency
from app.billing.serializers import StrictDecimalField, PricingPreviewSerializer
from app.clients.models import Client, normalize_phone
from .models import Parcel, ParcelImage, CashPayment, ParcelEvent


class ParcelInputSerializer(serializers.Serializer):
    sender = serializers.PrimaryKeyRelatedField(queryset=Client.objects.all())
    recipient = serializers.PrimaryKeyRelatedField(queryset=Client.objects.all())
    origin_agency = serializers.PrimaryKeyRelatedField(queryset=Agency.objects.filter(is_active=True), required=False)
    destination_agency = serializers.PrimaryKeyRelatedField(queryset=Agency.objects.filter(is_active=True))
    delivery_mode = serializers.ChoiceField(choices=['PICKUP', 'HOME_DELIVERY'])
    delivery_address = serializers.CharField(max_length=255, required=False, allow_blank=True, default='')
    delivery_city = serializers.CharField(max_length=150, required=False, allow_blank=True, default='')
    delivery_country = serializers.CharField(max_length=2, required=False, allow_blank=True, default='')
    delivery_phone = serializers.CharField(max_length=30, required=False, allow_blank=True, default='')
    description = serializers.CharField(max_length=1000)
    pricing_type = serializers.ChoiceField(choices=['STANDARD', 'FORFAIT'])
    actual_weight = StrictDecimalField(max_digits=10, decimal_places=3, min_value=Decimal('.001'), required=False)
    manual_amount = StrictDecimalField(max_digits=10, decimal_places=2, min_value=Decimal('.01'), required=False)
    image_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=False)
    quote_token = serializers.CharField(required=False)
    submission_key = serializers.UUIDField(required=False)
    version = serializers.IntegerField(min_value=1, required=False)
    reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    price_action = serializers.ChoiceField(choices=['CONFIRM', 'MODIFY'], required=False)
    final_amount = StrictDecimalField(max_digits=18, decimal_places=2, min_value=Decimal('.01'), required=False)
    adjustment_reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    payment_choice = serializers.ChoiceField(choices=['PAID', 'UNPAID'], required=False)
    expected_total = StrictDecimalField(max_digits=18, decimal_places=2, min_value=Decimal('.01'), required=False)

    def get_fields(self):
        fields = super().get_fields()
        parcel = self.context.get("parcel")
        if parcel:
            from django.db.models import Q
            for key in ("origin_agency", "destination_agency"):
                fields[key].queryset = Agency.objects.filter(Q(is_active=True) | Q(pk=getattr(parcel, key + "_id")))
        return fields

    def validate(self, attrs):
        unknown = set(self.initial_data) - set(self.fields)
        if unknown:
            raise serializers.ValidationError({key: 'Champ non autorisé.' for key in unknown})
        parcel = self.context.get('parcel')
        if not parcel:
            for field in ('price_action', 'payment_choice'):
                if field not in attrs:
                    raise serializers.ValidationError({field: 'Ce choix explicite est obligatoire.'})
        elif set(self.initial_data) & {'payment_choice', 'expected_total'}:
            raise serializers.ValidationError({'payment_choice': 'Utilisez l’opération d’encaissement séparée après enregistrement.'})
        historical_identity = bool(parcel and parcel.sender_id == attrs['sender'].pk and parcel.sender_snapshot.get('identity_number', '').strip())
        if not attrs['sender'].identity_number.strip() and not historical_identity:
            raise serializers.ValidationError({'sender': 'Identité de l’expéditeur manquante. Un Admin doit mettre à jour ce client.'})
        if len(set(attrs['image_ids'])) != len(attrs['image_ids']):
            raise serializers.ValidationError({'image_ids': 'Images dupliquées.'})
        from django.conf import settings
        if len(attrs['image_ids']) > settings.PARCEL_IMAGE_MAX_COUNT:
            raise serializers.ValidationError({'image_ids': f'Maximum {settings.PARCEL_IMAGE_MAX_COUNT} images.'})
        if attrs['delivery_mode'] == 'HOME_DELIVERY':
            for field in ('delivery_address', 'delivery_city', 'delivery_country', 'delivery_phone'):
                if not attrs.get(field):
                    raise serializers.ValidationError({field: 'Ce champ est requis pour la livraison à domicile.'})
            attrs['delivery_country'] = attrs['delivery_country'].upper()
            if attrs['delivery_country'] not in COUNTRY_CODES:
                raise serializers.ValidationError({'delivery_country': 'Sélectionnez un pays valide.'})
            import re
            attrs['delivery_phone'] = normalize_phone(attrs['delivery_phone'])
            if not re.fullmatch(r'\+[1-9]\d{6,14}', attrs['delivery_phone']):
                raise serializers.ValidationError({'delivery_phone': 'Utilisez un numéro international.'})
        else:
            for field in ('delivery_address', 'delivery_city', 'delivery_country', 'delivery_phone'):
                attrs[field] = ''
        pricing = {key: attrs[key] for key in ('pricing_type', 'delivery_mode', 'actual_weight', 'manual_amount') if key in attrs}
        checked = PricingPreviewSerializer(data=pricing)
        checked.is_valid(raise_exception=True)
        return attrs


class ParcelImageSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()
    class Meta:
        model = ParcelImage
        fields = ['id', 'url', 'size', 'content_type']
    def get_url(self, obj):
        return f'/api/v1/parcels/images/{obj.pk}/'


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CashPayment
        fields = ['amount', 'currency', 'collecting_agency', 'agency_snapshot', 'collector', 'collector_name', 'collected_at']


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParcelEvent
        fields = ['id', 'actor', 'actor_name', 'kind', 'reason', 'before', 'after', 'created_at']


class ParcelSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source='get_status_display')
    payment_state = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()
    images = ParcelImageSerializer(source="active_images", many=True)
    payment = serializers.SerializerMethodField()
    events = EventSerializer(many=True)
    class Meta:
        model = Parcel
        exclude = ['submission_key', 'submission_fingerprint']
    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get('request')
        if not request or request.user.role != 'ADMIN':
            fields.pop('events', None)
        return fields

    def get_payment_state(self, obj):
        return 'PAID' if obj.paid_at else 'UNPAID'
    def get_payment(self, obj):
        payment = getattr(obj, 'payment', None)
        user = self.context['request'].user
        if payment and (user.role == 'ADMIN' or payment.collecting_agency_id == user.agency_id):
            return PaymentSerializer(payment).data
        return None
    def get_permissions(self, obj):
        from .services import can_edit, can_collect
        user = self.context['request'].user
        return {'edit': can_edit(user, obj), 'collect': can_collect(user, obj),
                'cancel': user.role == 'ADMIN' and obj.status != 'CANCELLED',
                'print': obj.status != 'CANCELLED', 'price_locked': bool(obj.paid_at),
                'lock_reason': 'Colis annulé.' if obj.status == 'CANCELLED' else
                    'Étiquette émise : modification réservée à Admin avec motif.' if obj.label_issued_at else
                    'Seuls l’agence d’enregistrement et Admin peuvent modifier.' if not can_edit(user, obj) else ''}


class ParcelListSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source='get_status_display')
    class Meta:
        model = Parcel
        fields = ['id', 'tracking_number', 'sender_snapshot', 'recipient_snapshot', 'origin_snapshot',
                  'destination_snapshot', 'status', 'status_label', 'delivery_mode', 'total', 'currency',
                  'paid_at', 'label_issued_at', 'created_at']
    def to_representation(self, instance):
        result = super().to_representation(instance)
        for key in ('sender_snapshot', 'recipient_snapshot'):
            result[key] = {k: v for k, v in result[key].items() if k in ('first_name', 'last_name', 'phone')}
        return result
