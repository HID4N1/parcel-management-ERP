"""Read-only reporting over the existing cash collections."""
from datetime import datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.db.models import Count, Exists, OuterRef, Q, Sum
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from app.agencies.models import Agency
from app.users.models import User
from .models import CashPayment
from .services import actor_name, visible_parcels
from .views import ParcelAPI, ParcelPagination


class CollectionSerializer(serializers.ModelSerializer):
    tracking_number = serializers.CharField(source='parcel.tracking_number')
    parcel_status = serializers.CharField(source='parcel.status')
    parcel_status_label = serializers.CharField(source='parcel.get_status_display')
    can_open_parcel = serializers.BooleanField()

    class Meta:
        model = CashPayment
        fields = ['id', 'parcel', 'tracking_number', 'amount', 'currency', 'collected_at',
                  'collecting_agency', 'agency_snapshot', 'collector', 'collector_name',
                  'parcel_status', 'parcel_status_label', 'can_open_parcel']


class CollectionFilters(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True, max_length=100)
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    collector = serializers.IntegerField(required=False, min_value=1, max_value=9223372036854775807)
    collecting_agency = serializers.IntegerField(required=False, min_value=1, max_value=9223372036854775807)

    def validate(self, attrs):
        if attrs.get('date_from') and attrs.get('date_to') and attrs['date_from'] > attrs['date_to']:
            raise serializers.ValidationError({'date_to': 'La date de fin doit suivre la date de début.'})
        # The exclusive upper bound needs a representable following day.
        if attrs.get('date_to') and attrs['date_to'].year == 9999:
            raise serializers.ValidationError({'date_to': 'Date de fin hors limites.'})
        return attrs


class CollectionAPI(ParcelAPI):
    def collections(self, request):
        qs = CashPayment.objects.select_related('parcel', 'collecting_agency', 'collector')
        if request.user.role != 'ADMIN':
            qs = qs.filter(collecting_agency_id=request.user.agency_id)
        return qs.annotate(can_open_parcel=Exists(visible_parcels(request.user).filter(pk=OuterRef('parcel_id'))))


class CollectionListView(CollectionAPI):
    def get(self, request):
        filters = CollectionFilters(data=request.query_params)
        filters.is_valid(raise_exception=True)
        data = filters.validated_data
        if request.user.role != 'ADMIN' and 'collecting_agency' in data:
            raise ValidationError({'collecting_agency': 'Filtre réservé à Admin.'})
        base = self.collections(request)
        qs = base
        if data.get('search'):
            qs = qs.filter(parcel__tracking_number__icontains=data['search'])
        for key in ('collector', 'collecting_agency'):
            if key in data:
                qs = qs.filter(**{key + '_id': data[key]})
        local = ZoneInfo('Africa/Casablanca')
        if data.get('date_from'):
            qs = qs.filter(collected_at__gte=datetime.combine(data['date_from'], time.min, tzinfo=local))
        if data.get('date_to'):
            qs = qs.filter(collected_at__lt=datetime.combine(data['date_to'] + timedelta(days=1), time.min, tzinfo=local))
        totals = qs.aggregate(payment_count=Count('pk'), total_collected_mad=Sum('amount', filter=Q(currency='MAD')))
        totals['total_collected_mad'] = format(totals['total_collected_mad'] or Decimal('0'), '.2f')
        collectors = User.objects.filter(pk__in=base.values('collector_id')).order_by('first_name', 'last_name', 'id')
        options = {'collectors': [{'value': str(user.pk), 'label': actor_name(user)} for user in collectors]}
        if request.user.role == 'ADMIN':
            options['agencies'] = [{'value': str(agency.pk), 'label': agency.name} for agency in
                                   Agency.objects.filter(pk__in=base.values('collecting_agency_id')).order_by('name', 'id')]
        paginator = ParcelPagination()
        records = paginator.paginate_queryset(qs.order_by('-collected_at', '-id'), request)
        response = paginator.get_paginated_response(CollectionSerializer(records, many=True).data)
        response.data.update(summary=totals, options=options)
        return response


class CollectionDetailView(CollectionAPI):
    def get(self, request, pk):
        payment = get_object_or_404(self.collections(request), pk=pk)
        return Response(CollectionSerializer(payment).data)
