import uuid

from django.core.exceptions import ValidationError
from django.db import models


class TrackingCounter(models.Model):
    prefix = models.CharField(max_length=2)
    day = models.DateField()
    sequence = models.PositiveBigIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['prefix', 'day'], name='tracking_city_day_unique')]


class Parcel(models.Model):
    class Status(models.TextChoices):
        REGISTERED = 'REGISTERED', 'Enregistré'
        IN_TRANSIT = 'IN_TRANSIT', 'En transit'
        RECEIVED = 'RECEIVED', 'Reçu'
        AVAILABLE = 'AVAILABLE', 'Disponible au retrait'
        OUT_FOR_DELIVERY = 'OUT_FOR_DELIVERY', 'En livraison'
        DELIVERED = 'DELIVERED', 'Livré'
        CANCELLED = 'CANCELLED', 'Annulé'

    tracking_number = models.CharField(max_length=40, unique=True, editable=False)
    submission_key = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    submission_fingerprint = models.CharField(max_length=64, editable=False)
    sender = models.ForeignKey('clients.Client', on_delete=models.PROTECT, related_name='sent_parcels')
    recipient = models.ForeignKey('clients.Client', on_delete=models.PROTECT, related_name='received_parcels')
    sender_snapshot = models.JSONField()
    recipient_snapshot = models.JSONField()
    registration_agency = models.ForeignKey('agencies.Agency', on_delete=models.PROTECT, related_name='registered_parcels')
    registered_by = models.ForeignKey('users.User', on_delete=models.PROTECT, related_name='registered_parcels')
    origin_agency = models.ForeignKey('agencies.Agency', on_delete=models.PROTECT, related_name='origin_parcels')
    destination_agency = models.ForeignKey('agencies.Agency', on_delete=models.PROTECT, related_name='destination_parcels')
    current_agency = models.ForeignKey('agencies.Agency', on_delete=models.PROTECT, related_name='custody_parcels')
    registration_snapshot = models.JSONField()
    origin_snapshot = models.JSONField()
    destination_snapshot = models.JSONField()
    delivery_mode = models.CharField(max_length=16, choices=[('PICKUP', 'Retrait en agence'), ('HOME_DELIVERY', 'Livraison à domicile')])
    delivery_address = models.CharField(max_length=255, blank=True)
    delivery_city = models.CharField(max_length=150, blank=True)
    delivery_country = models.CharField(max_length=2, blank=True)
    delivery_phone = models.CharField(max_length=30, blank=True)
    description = models.CharField(max_length=1000)
    pricing_type = models.CharField(max_length=8, choices=[('STANDARD', 'STANDARD'), ('FORFAIT', 'FORFAIT')])
    actual_weight = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    billable_weight = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    total = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3, default='MAD')
    pricing_snapshot = models.JSONField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REGISTERED)
    paid_at = models.DateTimeField(null=True, blank=True)
    label_issued_at = models.DateTimeField(null=True, blank=True)
    financial_follow_up = models.BooleanField(default=False)
    version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at', '-id']

    @property
    def active_images(self):
        return self.images.filter(archived=False).defer("content")

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exclude(tracking_number=self.tracking_number).exists():
            raise ValidationError('Le numéro de suivi est immuable.')
        return super().save(*args, **kwargs)


class ParcelImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parcel = models.ForeignKey(Parcel, null=True, blank=True, on_delete=models.PROTECT, related_name='images')
    uploaded_by = models.ForeignKey('users.User', on_delete=models.PROTECT)
    archived = models.BooleanField(default=False)
    content = models.BinaryField()
    content_type = models.CharField(max_length=30)
    size = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)


class CashPayment(models.Model):
    parcel = models.OneToOneField(Parcel, on_delete=models.PROTECT, related_name='payment')
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3)
    collecting_agency = models.ForeignKey('agencies.Agency', on_delete=models.PROTECT)
    agency_snapshot = models.JSONField()
    collector = models.ForeignKey('users.User', on_delete=models.PROTECT)
    collector_name = models.CharField(max_length=255)
    collected_at = models.DateTimeField(auto_now_add=True)


class ParcelEvent(models.Model):
    parcel = models.ForeignKey(Parcel, on_delete=models.PROTECT, related_name='events')
    actor = models.ForeignKey('users.User', on_delete=models.PROTECT)
    actor_name = models.CharField(max_length=255)
    kind = models.CharField(max_length=30)
    reason = models.CharField(max_length=1000, blank=True)
    before = models.JSONField(default=dict)
    after = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']


class LabelIssuance(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parcel = models.ForeignKey(Parcel, on_delete=models.PROTECT, related_name='labels')
    actor = models.ForeignKey('users.User', on_delete=models.PROTECT)
    snapshot = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
