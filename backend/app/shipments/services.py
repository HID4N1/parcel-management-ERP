import hashlib
import json
import re
import unicodedata
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core import signing
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError

from app.billing.models import PricingConfiguration
from app.billing.services import calculate_preview
from .models import CashPayment, Parcel, ParcelEvent, ParcelImage, TrackingCounter


class Conflict(APIException):
    status_code = 409
    default_code = 'parcel_conflict'


def visible_parcels(user):
    qs = Parcel.objects.all()
    if user.role == 'ADMIN':
        return qs
    if user.role != 'AGENT' or not user.agency_id or not user.agency.is_active:
        return qs.none()
    return qs.filter(Q(origin_agency_id=user.agency_id) | Q(registration_agency_id=user.agency_id) |
                     Q(destination_agency_id=user.agency_id) | Q(current_agency_id=user.agency_id))


def can_edit(user, parcel):
    return parcel.status != 'CANCELLED' and (user.role == 'ADMIN' or
        (user.role == 'AGENT' and user.agency_id == parcel.registration_agency_id and not parcel.label_issued_at))


def can_collect(user, parcel):
    return not parcel.paid_at and parcel.status != 'CANCELLED' and (user.role == 'ADMIN' or
        (user.role == 'AGENT' and user.agency_id in (parcel.origin_agency_id, parcel.destination_agency_id)))


def actor_name(user):
    return user.get_full_name().strip() or user.email


def event(parcel, user, kind, before=None, after=None, reason=''):
    return ParcelEvent.objects.create(parcel=parcel, actor=user, actor_name=actor_name(user), kind=kind,
                                     before=before or {}, after=after or {}, reason=reason)


def client_snapshot(client):
    return {key: getattr(client, key) for key in ('id', 'first_name', 'last_name', 'phone', 'identity_number', 'address', 'city', 'country')}


def agency_snapshot(agency):
    return {key: getattr(agency, key) for key in ('id', 'name', 'city', 'country', 'address', 'phone')}


def city_prefix(city):
    # Latin letters after NFKD accent removal; pad one letter with X, fallback XX.
    letters = re.sub('[^A-Z]', '', unicodedata.normalize('NFKD', city).encode('ascii', 'ignore').decode().upper())
    return (letters + 'XX')[:2]


def next_tracking(origin):
    # Call inside the registration transaction, after locking the singleton tariff.
    day = timezone.now().astimezone(ZoneInfo('Africa/Casablanca')).date()
    counter, _ = TrackingCounter.objects.select_for_update().get_or_create(prefix=city_prefix(origin.city), day=day)
    counter.sequence += 1
    counter.save(update_fields=['sequence'])
    return f'CD{counter.prefix}-{day:%d%m%y}{counter.sequence:03d}'


def pricing_input(data):
    return {key: data[key] for key in ('pricing_type', 'delivery_mode', 'actual_weight', 'manual_amount') if key in data}


def quote(configuration, data, user):
    result = calculate_preview(configuration, **pricing_input(data))
    if data['pricing_type'] == 'FORFAIT':
        result['manual_amount'] = str(data['manual_amount'])
    result['settings'] = {key: str(getattr(configuration, key)) for key in (
        'pickup_rate', 'home_delivery_rate', 'weight_tolerance', 'minimum_billable_weight',
        'minimum_standard_price', 'minimum_forfait_price')}
    return result


def quote_response(result):
    return {'quote': result, 'quote_token': signing.dumps(result, salt='parcel-quote', compress=True)}


def revised_forfait_quote(configuration, data, user):
    """A raised minimum invalidates the entered FORFAIT amount; propose it explicitly."""
    if data['pricing_type'] != 'FORFAIT' or data['manual_amount'] >= configuration.minimum_forfait_price:
        return None
    try:
        accepted = signing.loads(data.get('quote_token', ''), salt='parcel-quote', max_age=3600)
    except signing.BadSignature:
        return None
    if accepted.get('configuration_revision') == configuration.revision:
        return None
    revised = {**data, 'manual_amount': configuration.minimum_forfait_price}
    return quote(configuration, revised, user)


def confirmed_quote(result, token):
    try:
        accepted = signing.loads(token or '', salt='parcel-quote', max_age=3600)
    except signing.BadSignature:
        accepted = None
    return accepted == result


def clean_temporary_uploads():
    return ParcelImage.objects.filter(parcel__isnull=True, created_at__lt=timezone.now() - timedelta(hours=settings.PARCEL_TEMP_UPLOAD_HOURS)).delete()[0]


def checked_images(data, user, parcel=None):
    images = list(ParcelImage.objects.select_for_update().defer('content').filter(pk__in=data['image_ids']))
    cutoff = timezone.now() - timedelta(hours=settings.PARCEL_TEMP_UPLOAD_HOURS)
    if len(images) != len(data['image_ids']) or any(
        (image.parcel_id != parcel.pk if image.parcel_id and parcel else bool(image.parcel_id)) or
        (not image.parcel_id and (image.uploaded_by_id != user.pk or image.created_at < cutoff)) for image in images
    ):
        raise ValidationError({'image_ids': 'Images absentes, expirées ou non autorisées. Réessayez le dépôt.'})
    return images


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()


def parcel_before(parcel):
    fields = ('sender_id', 'recipient_id', 'sender_snapshot', 'recipient_snapshot', 'destination_agency_id',
        'destination_snapshot', 'delivery_mode', 'delivery_address', 'delivery_city', 'delivery_country',
        'delivery_phone', 'description', 'pricing_type', 'actual_weight', 'billable_weight', 'total', 'pricing_snapshot', 'status')
    result = {key: getattr(parcel, key) for key in fields}
    result['image_ids'] = [str(pk) for pk in parcel.active_images.values_list('pk', flat=True)]
    return json.loads(json.dumps(result, default=str))


def apply_details(parcel, data, result=None):
    # Preserve historical snapshots unless that reference actually changes.
    for key in ('sender', 'recipient', 'destination_agency'):
        obj = data[key]
        if getattr(parcel, f'{key}_id', None) != obj.pk:
            setattr(parcel, key, obj)
            snapshot_key = 'destination_snapshot' if key == 'destination_agency' else f'{key}_snapshot'
            setattr(parcel, snapshot_key, agency_snapshot(obj) if key == 'destination_agency' else client_snapshot(obj))
    for key in ('delivery_mode', 'delivery_address', 'delivery_city', 'delivery_country', 'delivery_phone', 'description', 'pricing_type'):
        setattr(parcel, key, data[key])
    if result:
        parcel.actual_weight = data.get('actual_weight')
        parcel.billable_weight = result['billable_weight']
        parcel.total = result['final_amount']
        parcel.pricing_snapshot = result


def finalize_price(result, data, user):
    action = data.get('price_action')
    if action not in ('CONFIRM', 'MODIFY'):
        raise ValidationError({'price_action': 'Confirmez ou modifiez explicitement le prix final.'})
    from decimal import Decimal
    original = Decimal(result['final_amount'])
    final = original
    reason = ''
    if action == 'MODIFY':
        if 'final_amount' not in data or not data.get('adjustment_reason', '').strip():
            raise ValidationError({'adjustment_reason': 'Le prix final et un motif sont obligatoires.'})
        final = data['final_amount']
        minimum = Decimal(result['settings']['minimum_standard_price' if result['pricing_type'] == 'STANDARD' else 'minimum_forfait_price'])
        if final < minimum:
            raise ValidationError({'final_amount': f'Le prix final doit être au moins de {minimum} MAD.'})
        reason = data['adjustment_reason'].strip()
    elif 'final_amount' in data:
        raise ValidationError({'final_amount': 'Choisissez Modifier le prix pour saisir un montant.'})
    finalization = {'original_amount': str(original), 'final_amount': str(final), 'adjusted': final != original,
        'action': action, 'reason': reason, 'actor': user.pk, 'actor_name': actor_name(user), 'at': timezone.now().isoformat()}
    return {**result, 'calculated_amount': str(original), 'final_amount': str(final), 'finalization': finalization}


def collect_cash(parcel, user, agency):
    if not can_collect(user, parcel):
        raise PermissionDenied('Seuls Admin ou un Agent de l’origine/destination peuvent encaisser. Enregistrez ce colis non payé.')
    payment = CashPayment.objects.create(parcel=parcel, amount=parcel.total, currency=parcel.currency,
        collecting_agency=agency, agency_snapshot=agency_snapshot(agency), collector=user, collector_name=actor_name(user))
    parcel.paid_at = payment.collected_at
    parcel.version += 1
    parcel.save()
    event(parcel, user, 'CASH_COLLECTED', after={'amount': str(payment.amount), 'currency': payment.currency,
        'collecting_agency': agency_snapshot(agency), 'collected_at': payment.collected_at.isoformat()})
    return payment
