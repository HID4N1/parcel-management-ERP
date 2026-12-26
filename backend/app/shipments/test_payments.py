"""Reporting integration tests; all records live in Django's disposable database."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from django.db.models.deletion import ProtectedError
from rest_framework.test import APITestCase
from app.agencies.models import Agency
from app.clients.models import Client
from app.users.models import User
from .models import CashPayment, Parcel
from .services import agency_snapshot, client_snapshot, collect_cash


class PaymentReportingTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = Agency.objects.create(city='Rabat', country='MA', phone='+212612345678')
        cls.b = Agency.objects.create(city='Fes', country='MA', phone='+212612345679')
        cls.admin = User.objects.create_user(email='admin@payments.test', role='ADMIN')
        cls.agent = User.objects.create_user(email='agent@payments.test', role='AGENT', agency=cls.a)
        cls.peer = User.objects.create_user(email='peer@payments.test', role='AGENT', agency=cls.a)
        cls.other = User.objects.create_user(email='other@payments.test', role='AGENT', agency=cls.b)
        cls.driver = User.objects.create_user(email='driver@payments.test', role='DRIVER', is_superuser=True)
        cls.person = Client.objects.create(first_name='Test', last_name='Client', phone='+212612345678', created_by=cls.agent)

    def setUp(self):
        self.client.force_authenticate(self.admin)

    def payment(self, code='TRACK-A', agency=None, collector=None, amount='200.00'):
        parcel = Parcel.objects.create(tracking_number=code, submission_fingerprint=code,
            sender=self.person, recipient=self.person, sender_snapshot=client_snapshot(self.person),
            recipient_snapshot=client_snapshot(self.person), registration_agency=self.a, registered_by=self.agent,
            origin_agency=self.a, destination_agency=self.b, current_agency=self.a,
            registration_snapshot=agency_snapshot(self.a), origin_snapshot=agency_snapshot(self.a),
            destination_snapshot=agency_snapshot(self.b), delivery_mode='PICKUP', description='Test',
            pricing_type='FORFAIT', total=amount, pricing_snapshot={'final_amount': amount})
        return collect_cash(parcel, collector or self.agent, agency or self.a)

    def detail(self, payment):
        return self.client.get(f'/api/v1/payments/{payment.pk}/')

    def test_admin_and_agent_isolation_including_direct_ids_and_embedded_records(self):
        own = self.payment(collector=self.peer)
        other = self.payment('TRACK-B', self.b, self.other)
        result = self.client.get('/api/v1/payments/').data
        self.assertEqual(result['count'], 2)
        self.assertEqual(result['summary'], {'payment_count': 2, 'total_collected_mad': '400.00'})
        self.assertEqual(self.detail(other).status_code, 200)
        self.client.force_authenticate(self.agent)
        result = self.client.get('/api/v1/payments/').data
        self.assertEqual([item['id'] for item in result['results']], [own.pk])
        self.assertEqual(result['summary']['total_collected_mad'], '200.00')
        self.assertEqual([option['value'] for option in result['options']['collectors']], [str(self.peer.pk)])
        self.assertNotIn('agencies', result['options'])
        self.assertEqual(self.detail(own).status_code, 200)
        self.assertEqual(self.detail(other).status_code, 404)
        parcel = self.client.get(f'/api/v1/parcels/{other.parcel_id}/')
        self.assertEqual(parcel.status_code, 200)
        self.assertIsNone(parcel.data['payment'])
        self.assertEqual(parcel.data['payment_state'], 'PAID')
        self.assertEqual(self.client.get('/api/v1/payments/', {'collector': self.other.pk}).data['count'], 0)
        self.assertEqual(self.client.get('/api/v1/payments/', {'collecting_agency': self.b.pk}).status_code, 400)

    def test_driver_inactive_and_anonymous_denial(self):
        payment = self.payment()
        self.client.force_authenticate(self.driver)
        self.assertEqual(self.client.get('/api/v1/payments/').status_code, 403)
        self.assertEqual(self.detail(payment).status_code, 403)
        self.agent.is_active = False
        self.client.force_authenticate(self.agent)
        self.assertEqual(self.client.get('/api/v1/payments/').status_code, 403)
        self.assertEqual(self.detail(payment).status_code, 403)
        self.agent.is_active = True
        self.a.is_active = False
        self.a.save()
        self.client.force_authenticate(self.agent)
        self.assertEqual(self.client.get('/api/v1/payments/').status_code, 403)
        self.assertEqual(self.detail(payment).status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/v1/payments/').status_code, 401)

    def test_combined_filters_search_and_validation(self):
        match = self.payment('CD-FIND-001', collector=self.peer)
        self.payment('CD-FIND-002', self.b, self.other)
        self.payment('OTHER', collector=self.peer)
        CashPayment.objects.filter(pk=match.pk).update(collected_at=datetime(2026, 7, 9, 12, tzinfo=timezone.utc))
        result = self.client.get('/api/v1/payments/', {'search': 'find', 'collector': self.peer.pk,
            'collecting_agency': self.a.pk, 'date_from': '2026-07-09', 'date_to': '2026-07-09'})
        self.assertEqual(result.status_code, 200)
        self.assertEqual([item['id'] for item in result.data['results']], [match.pk])
        self.assertEqual(result.data['summary']['total_collected_mad'], '200.00')
        for params in ({'date_from': 'bad'}, {'date_from': '2026-09-02', 'date_to': '2026-09-01'},
                       {'collector': 'oops'}, {'collector': '-1'}, {'collecting_agency': '0'}, {'date_to': '9999-12-31'}):
            self.assertEqual(self.client.get('/api/v1/payments/', params).status_code, 400, params)

    def test_casablanca_inclusive_date_boundaries_seasonal_offsets(self):
        payment = self.payment()
        for day in ('2026-01-15', '2026-03-01', '2026-07-09'):
            start = datetime.fromisoformat(day).replace(tzinfo=ZoneInfo('Africa/Casablanca'))
            end = start + timedelta(days=1)
            for timestamp, count in ((start - timedelta(microseconds=1), 0), (start, 1),
                                     (end - timedelta(microseconds=1), 1), (end, 0)):
                CashPayment.objects.filter(pk=payment.pk).update(collected_at=timestamp)
                response = self.client.get('/api/v1/payments/', {'date_from': day, 'date_to': day})
                self.assertEqual(response.data['count'], count, (day, timestamp))

    def test_summary_all_pages_and_stable_ordering(self):
        records = [self.payment(f'TRACK-{i}', amount='201.25') for i in range(23)]
        CashPayment.objects.update(collected_at=datetime(2026, 7, 9, 12, tzinfo=timezone.utc))
        first = self.client.get('/api/v1/payments/').data
        second = self.client.get('/api/v1/payments/', {'page': 2}).data
        self.assertEqual(first['count'], 23)
        self.assertEqual(first['summary'], {'payment_count': 23, 'total_collected_mad': '4628.75'})
        self.assertEqual(first['summary'], second['summary'])
        self.assertEqual([r['id'] for r in first['results'] + second['results']], [r.pk for r in reversed(records)])
        self.assertEqual(self.client.get('/api/v1/payments/', {'search': 'missing'}).data['summary'],
                         {'payment_count': 0, 'total_collected_mad': '0.00'})

    def test_cancelled_read_only_and_deleted_records(self):
        payment = self.payment()
        parcel = payment.parcel
        cancelled = self.client.post(f'/api/v1/parcels/{parcel.pk}/cancel/',
            {'version': parcel.version, 'reason': 'Test annulation'}, format='json')
        self.assertEqual(cancelled.status_code, 200, cancelled.data)
        self.assertEqual(self.detail(payment).data['parcel_status'], 'CANCELLED')
        result = self.client.get('/api/v1/payments/').data
        self.assertEqual(result['summary']['payment_count'], 1)
        self.assertEqual(result['results'][0]['parcel_status_label'], 'Annulé')
        for method in ('post', 'patch', 'put', 'delete'):
            self.assertEqual(getattr(self.client, method)(f'/api/v1/payments/{payment.pk}/', {}, format='json').status_code, 405)
        self.assertEqual(self.client.post('/api/v1/payments/', {}, format='json').status_code, 405)
        for obj in (payment.collector, payment.collecting_agency, parcel):
            with self.assertRaises(ProtectedError):
                obj.delete()
        url = f'/api/v1/payments/{payment.pk}/'
        payment.delete()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get('/api/v1/payments/').data['count'], 0)

    def test_parcel_link_uses_current_authorized_visibility(self):
        payment = self.payment()
        Parcel.objects.filter(pk=payment.parcel_id).update(registration_agency=self.b, origin_agency=self.b,
            destination_agency=self.b, current_agency=self.b)
        self.client.force_authenticate(self.agent)
        response = self.detail(payment)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data['can_open_parcel'])
        self.assertEqual(self.client.get(f'/api/v1/parcels/{payment.parcel_id}/').status_code, 404)

    def test_existing_full_collection_duplicate_protection_and_paid_lock(self):
        payment = self.payment(amount='234.56')
        self.assertEqual(str(payment.amount), '234.56')
        self.assertEqual(payment.currency, 'MAD')
        parcel = payment.parcel
        self.client.force_authenticate(self.agent)
        response = self.client.post(f'/api/v1/parcels/{parcel.pk}/collect/',
            {'version': parcel.version, 'expected_total': '234.56'}, format='json')
        self.assertEqual(response.status_code, 403)
        self.assertEqual(CashPayment.objects.filter(parcel=parcel).count(), 1)
        self.assertTrue(self.client.get(f'/api/v1/parcels/{parcel.pk}/').data['permissions']['price_locked'])
