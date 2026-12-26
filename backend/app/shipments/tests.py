from rest_framework.test import APITestCase
from app.agencies.models import Agency
from app.users.models import User


class ParcelContractTests(APITestCase):
    def test_registration_is_agent_only(self):
        admin = User.objects.create_user(email='parcel-admin@test.test', role='ADMIN', password='Pass123456!')
        self.client.force_authenticate(admin)
        self.assertEqual(self.client.post('/api/v1/parcels/', {}, format='json').status_code, 403)

    def test_driver_has_no_parcel_access(self):
        driver = User.objects.create_user(email='parcel-driver@test.test', role='DRIVER', password='Pass123456!')
        self.client.force_authenticate(driver)
        self.assertEqual(self.client.get('/api/v1/parcels/').status_code, 403)

import io
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone as datetime_timezone
from decimal import Decimal
from unittest.mock import patch

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import close_old_connections
from django.test import TransactionTestCase
from rest_framework.test import APIClient
from app.billing.models import PricingConfiguration
from app.clients.models import Client
from .models import Parcel, ParcelImage, CashPayment, TrackingCounter, LabelIssuance
from .services import city_prefix, clean_temporary_uploads


class ParcelFlowTests(APITestCase):
    def setUp(self):
        self.origin = Agency.objects.create(city='Casablanca', country='MA', address='Rue A', phone='+212612345678')
        self.destination = Agency.objects.create(city='Rabat', country='MA', address='Rue B', phone='+212612345679')
        self.hub = Agency.objects.create(city='Tanger', country='MA', address='Rue H', phone='+212612345670', is_hub=True)
        self.agent = User.objects.create_user(email='agent@parcels.test', role='AGENT', agency=self.origin)
        self.hub_agent = User.objects.create_user(email='hub@parcels.test', role='AGENT', agency=self.hub)
        self.destination_agent = User.objects.create_user(email='destination@parcels.test', role='AGENT', agency=self.destination)
        self.admin = User.objects.create_user(email='admin@parcels.test', role='ADMIN')
        self.sender = Client.objects.create(first_name='Sara', last_name='Alaoui', phone='+212612345678', identity_number='AB123', created_by=self.agent)
        self.recipient = Client.objects.create(first_name='Ali', last_name='Amrani', phone='+212612345679', created_by=self.agent)
        self.client.force_authenticate(self.agent)
        self.image = self.upload()
        self.data = {'sender': self.sender.pk, 'recipient': self.recipient.pk, 'destination_agency': self.destination.pk,
            'description': 'Vêtements', 'delivery_mode': 'PICKUP', 'pricing_type': 'STANDARD', 'actual_weight': '10.600',
            'image_ids': [self.image], 'submission_key': str(uuid.uuid4()), 'price_action': 'CONFIRM', 'payment_choice': 'UNPAID'}
        self.data.update(self.get_quote())

    def upload(self):
        output = io.BytesIO()
        Image.new('RGB', (30, 30), 'red').save(output, format='PNG')
        response = self.client.post('/api/v1/parcels/images/', {'file': SimpleUploadedFile('photo.png', output.getvalue(), content_type='image/png')}, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        return response.data['id']

    def get_quote(self, data=None):
        data = data or {'pricing_type': 'STANDARD', 'delivery_mode': 'PICKUP', 'actual_weight': '10.600'}
        result = self.client.post('/api/v1/parcels/quote/', data, format='json')
        self.assertEqual(result.status_code, 200, result.data)
        return {'quote_token': result.data['quote_token']}

    def create(self, **changes):
        result = self.client.post('/api/v1/parcels/', {**self.data, **changes}, format='json')
        return result

    def registered(self, **changes):
        response = self.create(**changes)
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def edit_data(self):
        return {key: value for key, value in self.data.items() if key not in ('price_action', 'payment_choice', 'cash_acknowledged', 'expected_total')}

    def detail_url(self, parcel):
        return f"/api/v1/parcels/{parcel['id']}/"

    def collect(self, parcel):
        return self.client.post(self.detail_url(parcel) + 'collect/', {'version': parcel['version'], 'expected_total': parcel['total']}, format='json')

    def test_registration_snapshots_and_idempotence(self):
        p = self.registered()
        self.assertRegex(p['tracking_number'], r'^CDCA-\d{6}001$')
        self.assertEqual(p['current_agency'], self.origin.pk)
        self.assertEqual(p['registration_agency'], self.origin.pk)
        self.assertEqual(p['total'], '220.00')
        self.assertEqual(p['pricing_snapshot']['settings']['pickup_rate'], '20.00')
        self.assertEqual(p['payment_state'], 'UNPAID')
        self.assertEqual(p['status_label'], 'Enregistré')
        self.assertEqual(self.create().status_code, 200)
        self.assertEqual(Parcel.objects.count(), 1)
        self.sender.first_name = 'Changed'; self.sender.save()
        self.origin.city = 'Fès'; self.origin.save()
        self.agent.agency = self.hub; self.agent.save()
        self.client.force_authenticate(self.admin)
        saved = self.client.get(self.detail_url(p)).data
        self.assertEqual(saved['sender_snapshot']['first_name'], 'Sara')
        self.assertEqual(saved['origin_snapshot']['city'], 'Casablanca')
        self.assertEqual(saved['registration_agency'], self.origin.pk)

    def test_forged_agencies_and_active_selection(self):
        for field in ('registration_agency', 'current_agency', 'registered_by', 'status', 'total', 'tracking_number'):
            with self.subTest(field=field): self.assertEqual(self.create(**{field: self.hub.pk}).status_code, 400)
        self.assertEqual(self.create(origin_agency=self.hub.pk).status_code, 400)
        self.destination.is_active = False; self.destination.save()
        self.assertEqual(self.create().status_code, 400)
        self.assertEqual(Parcel.objects.count(), 0)

    def test_hub_origin_and_scoping(self):
        self.client.force_authenticate(self.hub_agent)
        self.data['image_ids'] = [self.upload()]
        self.assertEqual(self.create().status_code, 400)
        p = self.registered(origin_agency=self.origin.pk)
        self.assertTrue(p['tracking_number'].startswith('CDCA-'))
        self.assertEqual(p['current_agency'], self.hub.pk)
        self.assertEqual(p['registration_agency'], self.hub.pk)
        self.client.force_authenticate(self.agent)
        self.assertEqual(self.client.get(self.detail_url(p)).status_code, 200)
        self.assertFalse(self.client.get(self.detail_url(p)).data['permissions']['edit'])
        # A different hub is not globally privileged.
        other = Agency.objects.create(city='Oujda', country='MA', phone='+212612345671', is_hub=True)
        stranger = User.objects.create_user(email='other@parcels.test', role='AGENT', agency=other)
        self.client.force_authenticate(stranger)
        self.assertEqual(self.client.get('/api/v1/parcels/').data['count'], 0)
        self.assertEqual(self.client.get(self.detail_url(p)).status_code, 404)
        self.assertEqual(self.client.get(p['images'][0]['url']).status_code, 403)

    def test_required_fields_identity_same_client_and_home(self):
        for changes in ({'description': ''}, {'image_ids': []}, {'image_ids': [str(uuid.uuid4())]},
                        {'delivery_mode': 'HOME_DELIVERY'}, {'actual_weight': '0'}, {'actual_weight': '-1'}):
            with self.subTest(changes=changes): self.assertEqual(self.create(**changes).status_code, 400)
        self.sender.identity_number = ''; self.sender.save()
        self.assertIn('Admin', str(self.create().data))
        self.sender.identity_number = 'AB123'; self.sender.save()
        self.data['recipient'] = self.sender.pk
        p = self.registered()
        self.assertEqual(p['sender'], p['recipient'])

    def test_home_and_forfait_use_existing_pricing(self):
        self.data.update(delivery_mode='HOME_DELIVERY', delivery_address='12 Rue X', delivery_city='Rabat', delivery_country='MA', delivery_phone='+212612345679')
        self.data.update(self.get_quote({'pricing_type': 'STANDARD', 'delivery_mode': 'HOME_DELIVERY', 'actual_weight': '10.600'}))
        self.assertEqual(self.registered()['total'], '330.00')
        self.data.update(submission_key=str(uuid.uuid4()), pricing_type='FORFAIT', manual_amount='250.00', image_ids=[self.upload()])
        self.data.pop('actual_weight')
        self.data.update(self.get_quote({'pricing_type': 'FORFAIT', 'delivery_mode': 'HOME_DELIVERY', 'manual_amount': '250.00'}))
        p = self.registered()
        self.assertEqual(p['total'], '250.00')
        self.assertIsNone(p['actual_weight'])
        self.assertIsNone(p['billable_weight'])

    def test_quote_changed_requires_explicit_confirmation(self):
        configuration = PricingConfiguration.objects.get(pk=1)
        configuration.pickup_rate = Decimal('25'); configuration.revision += 1; configuration.save()
        result = self.create()
        self.assertEqual(result.status_code, 409)
        self.assertEqual(Parcel.objects.count(), 0)
        updated = result.data['error']['details']
        self.assertEqual(updated['quote']['final_amount'], '275.00')
        self.data['quote_token'] = updated['quote_token']
        p = self.registered()
        configuration.pickup_rate = Decimal('40'); configuration.save()
        self.assertEqual(self.client.get(self.detail_url(p)).data['total'], '275.00')

    def test_label_lock_reprint_and_payment_snapshot(self):
        p = self.registered()
        result = self.client.post(self.detail_url(p) + 'labels/', {'version': p['version']}, format='json')
        self.assertEqual(result.status_code, 201, result.data)
        p = result.data['parcel']
        self.assertIsNotNone(p['label_issued_at'])
        self.assertFalse(p['permissions']['edit'])
        self.assertEqual(self.client.patch(self.detail_url(p), {**self.edit_data(), 'version': p['version']}, format='json').status_code, 403)
        page = self.client.get(result.data['url'])
        html = page.content.decode()
        self.assertIn('size:100mm 150mm', html)
        self.assertIn('Code 128 ' + p['tracking_number'], html)
        self.assertNotIn('AB123', html)
        self.assertIn('Non payé à l’émission', html)
        paid = self.collect(p)
        self.assertEqual(paid.status_code, 200, paid.data)
        self.assertIn('Non payé à l’émission', self.client.get(result.data['url']).content.decode())
        reprint = self.client.post(self.detail_url(p) + 'labels/', {'version': paid.data['version']}, format='json')
        self.assertEqual(reprint.status_code, 201)
        self.assertIn('Payé à l’émission', self.client.get(reprint.data['url']).content.decode())
        self.assertEqual(LabelIssuance.objects.count(), 2)

    def test_cash_permissions_full_total_duplicates_and_paid_lock(self):
        p = self.registered()
        self.client.force_authenticate(self.hub_agent)
        self.assertEqual(self.collect(p).status_code, 404)
        self.client.force_authenticate(self.destination_agent)
        self.assertEqual(self.client.post(self.detail_url(p) + 'collect/', {'version': p['version'], 'expected_total': '1.00'}, format='json').status_code, 409)
        paid = self.collect(p)
        self.assertEqual(paid.status_code, 200, paid.data)
        self.assertEqual(self.collect(p).status_code, 403)
        self.assertEqual(CashPayment.objects.count(), 1)
        self.assertEqual(CashPayment.objects.get().collecting_agency_id, self.destination.pk)
        self.client.force_authenticate(self.admin)
        data = {**self.edit_data(), 'version': paid.data['version'], 'reason': 'Correction', 'actual_weight': '20.000', 'price_action': 'CONFIRM'}
        self.assertEqual(self.client.patch(self.detail_url(p), data, format='json').status_code, 403)
        data.pop('price_action', None)
        data['actual_weight'] = '10.600'; data['description'] = 'Description corrigée'
        self.assertEqual(self.client.patch(self.detail_url(p), data, format='json').status_code, 200)

    def test_admin_finalization_and_cancellation_preserves_payment(self):
        p = self.registered()
        self.client.force_authenticate(self.admin)
        data = {**self.edit_data(), 'version': p['version'], 'price_action': 'MODIFY', 'final_amount': '210.00'}
        self.assertEqual(self.client.patch(self.detail_url(p), data, format='json').status_code, 400)
        data['reason'] = 'Geste commercial'
        data['adjustment_reason'] = 'Geste commercial'
        q = self.get_quote({'pricing_type': 'STANDARD', 'delivery_mode': 'PICKUP', 'actual_weight': '10.600'})
        data.update(q)
        result = self.client.patch(self.detail_url(p), data, format='json')
        self.assertEqual(result.status_code, 200, result.data)
        p = result.data
        collected = self.client.post(self.detail_url(p) + 'collect/', {'version': p['version'], 'expected_total': p['total'], 'collecting_agency': self.origin.pk}, format='json')
        self.assertEqual(collected.status_code, 200, collected.data)
        p = collected.data
        self.assertEqual(self.client.post(self.detail_url(p) + 'cancel/', {'version': p['version']}, format='json').status_code, 400)
        cancelled = self.client.post(self.detail_url(p) + 'cancel/', {'version': p['version'], 'reason': 'Demande du client'}, format='json')
        self.assertEqual(cancelled.status_code, 200)
        self.assertTrue(cancelled.data['financial_follow_up'])
        self.assertEqual(cancelled.data['payment']['amount'], '210.00')
        self.assertEqual(CashPayment.objects.count(), 1)
        self.assertEqual(self.collect(cancelled.data).status_code, 403)

    def test_edit_versions_new_quotes_and_last_image(self):
        p = self.registered()
        data = {**self.edit_data(), 'version': p['version'], 'actual_weight': '20.000', 'price_action': 'CONFIRM'}
        result = self.client.patch(self.detail_url(p), data, format='json')
        self.assertEqual(result.status_code, 409)
        data['quote_token'] = result.data['error']['details']['quote_token']
        result = self.client.patch(self.detail_url(p), data, format='json')
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual(result.data['total'], '400.00')
        self.assertEqual(self.client.patch(self.detail_url(p), data, format='json').status_code, 409)
        data.update(version=result.data['version'], image_ids=[])
        self.assertEqual(self.client.patch(self.detail_url(p), data, format='json').status_code, 400)

    def test_private_upload_validation_and_cleanup(self):
        bad = self.client.post('/api/v1/parcels/images/', {'file': SimpleUploadedFile('fake.jpg', b'<svg>bad</svg>', content_type='image/jpeg')}, format='multipart')
        self.assertEqual(bad.status_code, 400)
        p = self.registered()
        response = self.client.get(p['images'][0]['url'])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Cache-Control'], 'no-store, private')
        self.assertEqual(self.client.delete(p['images'][0]['url']).status_code, 404)
        from django.utils import timezone
        from datetime import timedelta
        temp = self.upload()
        ParcelImage.objects.update(created_at=timezone.now() - timedelta(days=2))
        self.assertEqual(clean_temporary_uploads(), 1)
        self.assertTrue(ParcelImage.objects.filter(pk=self.image, parcel_id=p['id']).exists())
        self.assertFalse(ParcelImage.objects.filter(pk=temp).exists())
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(p['images'][0]['url']).status_code, 401)

    def test_tracking_shared_prefix_expansion_and_timezone(self):
        from zoneinfo import ZoneInfo
        fixed = datetime(2026, 12, 25, 0, 30, tzinfo=ZoneInfo('Africa/Casablanca')).astimezone(datetime_timezone.utc)
        from zoneinfo import ZoneInfo
        day = fixed.astimezone(ZoneInfo('Africa/Casablanca')).date()
        TrackingCounter.objects.create(prefix='CA', day=day, sequence=999)
        with patch('app.shipments.services.timezone.now', return_value=fixed):
            p = self.registered()
            self.assertEqual(p['tracking_number'], 'CDCA-2512261000')
            same_city = Agency.objects.create(city='Cálais', country='FR', phone='+33612345678')
            self.hub_agent.agency = same_city; self.hub_agent.save()
            self.client.force_authenticate(self.hub_agent)
            self.data.update(image_ids=[self.upload()], submission_key=str(uuid.uuid4()))
            self.assertEqual(self.registered()['tracking_number'], 'CDCA-2512261001')
        for city, expected in [('Évry', 'EV'), ('A', 'AX'), ('東京', 'XX'), (' 7 ', 'XX')]:
            self.assertEqual(city_prefix(city), expected)
        parcel = Parcel.objects.get(pk=p['id']); parcel.tracking_number = 'CHANGED'
        with self.assertRaises(Exception): parcel.save()

    def test_changed_forfait_minimum_returns_updated_quote(self):
        self.data.pop('actual_weight')
        self.data.update(pricing_type='FORFAIT', manual_amount='250.00')
        self.data.update(self.get_quote({'pricing_type': 'FORFAIT', 'delivery_mode': 'PICKUP', 'manual_amount': '250.00'}))
        config = PricingConfiguration.objects.get(pk=1)
        config.minimum_forfait_price = Decimal('300'); config.revision += 1; config.save()
        response = self.create()
        self.assertEqual(response.status_code, 409, response.data)
        updated = response.data['error']['details']
        self.assertEqual(updated['quote']['final_amount'], '300.00')
        self.data.update(quote_token=updated['quote_token'], manual_amount='300.00')
        self.assertEqual(self.registered()['total'], '300.00')

    def test_hub_registration_does_not_grant_cash_rights(self):
        self.client.force_authenticate(self.hub_agent)
        self.data['image_ids'] = [self.upload()]
        p = self.registered(origin_agency=self.origin.pk)
        self.assertEqual(self.collect(p).status_code, 403)

    def test_malformed_requests_and_legacy_override_fields_are_rejected(self):
        for path in ('/parcels/', '/parcels/quote/'):
            self.assertEqual(self.client.post('/api/v1' + path, [], format='json').status_code, 400)
        data = {'pricing_type': 'STANDARD', 'delivery_mode': 'PICKUP', 'actual_weight': '10.600', 'override_amount': '1.00', 'reason': 'Forged'}
        self.assertEqual(self.client.post('/api/v1/parcels/quote/', data, format='json').status_code, 400)
        self.assertEqual(self.create(override_amount='1.00', reason='Forged').status_code, 400)

    def test_qr_and_code128_receive_the_immutable_tracking_content(self):
        from .labels import label_codes
        import qrcode
        import barcode
        actual_qr = qrcode.QRCode(box_size=8, border=4)
        actual_barcode = barcode.get('code128', 'CDCA-2512261000')
        with patch('app.shipments.labels.qrcode.QRCode', return_value=actual_qr), patch('app.shipments.labels.barcode.get', return_value=actual_barcode) as factory:
            rendered = label_codes('CDCA-2512261000')
        factory.assert_called_once()
        self.assertEqual(actual_barcode.get_fullcode(), 'CDCA-2512261000')
        self.assertEqual(b''.join(chunk.data for chunk in actual_qr.data_list).decode(), 'CDCA-2512261000')
        self.assertEqual(actual_qr.border, 4)
        import base64
        self.assertTrue(base64.b64decode(rendered['qr_data']).startswith(b'\x89PNG'))
        self.assertIn(b'<svg', base64.b64decode(rendered['barcode_data']))

    def test_timezone_uses_casablanca_across_utc_midnight(self):
        from .services import next_tracking
        from django.db import transaction
        with patch('app.shipments.services.timezone.now', return_value=datetime(2025, 12, 24, 23, 30, tzinfo=datetime_timezone.utc)), transaction.atomic():
            self.assertEqual(next_tracking(self.origin), 'CDCA-251225001')

    def test_confirmed_repricing_during_edit_matches_displayed_quote(self):
        p = self.registered()
        config = PricingConfiguration.objects.get(pk=1)
        config.pickup_rate = Decimal('30'); config.revision += 1; config.save()
        q = self.get_quote()
        data = {**self.edit_data(), **q, 'version': p['version'], 'description': 'Clarification du contenu', 'price_action': 'CONFIRM'}
        response = self.client.patch(self.detail_url(p), data, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['total'], '330.00')
        self.assertEqual(response.data['pricing_snapshot']['configuration_revision'], 2)

    def test_existing_parcel_edits_preserve_historical_identity_and_inactive_destination(self):
        p = self.registered()
        self.sender.identity_number = ''; self.sender.phone = '+212699999999'; self.sender.save()
        self.destination.is_active = False; self.destination.save()
        response = self.client.patch(self.detail_url(p), {**self.edit_data(), 'version': p['version'], 'description': 'Contenu précisé'}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['sender_snapshot']['identity_number'], 'AB123')
        self.assertEqual(response.data['sender_snapshot']['phone'], '+212612345678')


class ParcelConcurrencyTests(TransactionTestCase):
    # A file-backed SQLite DB is selected for this suite by DJANGO_TEST_DB_PATH.
    # PostgreSQL runs the same requests using select_for_update row locks.
    upload = ParcelFlowTests.upload
    get_quote = ParcelFlowTests.get_quote
    edit_data = ParcelFlowTests.edit_data

    def setUp(self):
        PricingConfiguration.objects.get_or_create(pk=1)
        self.client = APIClient()
        ParcelFlowTests.setUp(self)

    def parallel(self, operations):
        from threading import Barrier
        barrier = Barrier(len(operations))
        def run(operation):
            close_old_connections()
            client = APIClient(); client.force_authenticate(self.agent)
            try:
                barrier.wait(timeout=10)
                return operation(client)
            finally:
                close_old_connections()
        with ThreadPoolExecutor(max_workers=len(operations)) as pool:
            return list(pool.map(run, operations))

    def register(self):
        response = self.client.post('/api/v1/parcels/', self.data, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def test_concurrent_registration_uses_unique_shared_daily_sequence(self):
        payloads = [self.data, {**self.data, 'submission_key': str(uuid.uuid4()), 'image_ids': [self.upload()]}]
        responses = self.parallel([lambda client, body=body: client.post('/api/v1/parcels/', body, format='json') for body in payloads])
        self.assertEqual([response.status_code for response in responses], [201, 201], [r.data for r in responses])
        numbers = sorted(response.data['tracking_number'] for response in responses)
        self.assertTrue(numbers[0].endswith('001'))
        self.assertTrue(numbers[1].endswith('002'))
        self.assertEqual(Parcel.objects.count(), 2)

    def test_concurrent_repeated_registration_is_idempotent(self):
        responses = self.parallel([lambda client: client.post('/api/v1/parcels/', self.data, format='json')] * 2)
        self.assertEqual(sorted(response.status_code for response in responses), [200, 201], [r.data for r in responses])
        self.assertEqual(Parcel.objects.count(), 1)
        self.assertEqual(TrackingCounter.objects.get().sequence, 1)

    def test_concurrent_collection_creates_one_payment(self):
        p = self.register()
        url = f"/api/v1/parcels/{p['id']}/collect/"
        body = {'version': p['version'], 'expected_total': p['total']}
        responses = self.parallel([lambda client: client.post(url, body, format='json')] * 2)
        self.assertEqual(sorted(response.status_code for response in responses), [200, 403], [r.data for r in responses])
        self.assertEqual(CashPayment.objects.count(), 1)
        self.assertEqual(Parcel.objects.get().paid_at, CashPayment.objects.get().collected_at)

    def test_concurrent_label_issuance_and_edit_cannot_bypass_lock(self):
        p = self.register()
        url = f"/api/v1/parcels/{p['id']}/"
        body = {**self.edit_data(), 'version': p['version'], 'description': 'Updated before issuance'}
        responses = self.parallel([
            lambda client: client.post(url + 'labels/', {'version': p['version']}, format='json'),
            lambda client: client.patch(url, body, format='json'),
        ])
        self.assertIn([r.status_code for r in responses], ([201, 403], [409, 200]), [r.data for r in responses])
        parcel = Parcel.objects.get()
        if not parcel.label_issued_at:
            response = self.client.post(url + 'labels/', {'version': parcel.version}, format='json')
            self.assertEqual(response.status_code, 201)
        parcel.refresh_from_db()
        body['version'] = parcel.version
        self.assertEqual(self.client.patch(url, body, format='json').status_code, 403)

    def test_concurrent_payment_and_price_edit_cannot_change_paid_total(self):
        p = self.register()
        url = f"/api/v1/parcels/{p['id']}/"
        q = self.get_quote({'pricing_type': 'STANDARD', 'delivery_mode': 'PICKUP', 'actual_weight': '20.000'})
        body = {**self.edit_data(), **q, 'version': p['version'], 'actual_weight': '20.000', 'price_action': 'CONFIRM'}
        responses = self.parallel([
            lambda client: client.post(url + 'collect/', {'version': p['version'], 'expected_total': p['total']}, format='json'),
            lambda client: client.patch(url, body, format='json'),
        ])
        self.assertIn([r.status_code for r in responses], ([200, 409], [409, 200]), [r.data for r in responses])
        parcel = Parcel.objects.get()
        if parcel.paid_at:
            self.assertEqual(parcel.total, CashPayment.objects.get().amount)
        else:
            self.assertEqual(parcel.total, Decimal('400'))
            self.assertFalse(CashPayment.objects.exists())


    def test_concurrent_paid_registration_retry_creates_one_parcel_and_payment(self):
        data = {**self.data, 'payment_choice': 'PAID', 'expected_total': '220.00'}
        responses = self.parallel([lambda client: client.post('/api/v1/parcels/', data, format='json')] * 2)
        self.assertEqual(sorted(response.status_code for response in responses), [200, 201], [r.data for r in responses])
        self.assertEqual(Parcel.objects.count(), 1)
        self.assertEqual(CashPayment.objects.count(), 1)
        self.assertEqual(Parcel.objects.get().total, CashPayment.objects.get().amount)
