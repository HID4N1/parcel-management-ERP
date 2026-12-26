from decimal import Decimal
from unittest.mock import patch

from rest_framework.test import APITestCase

from app.billing.models import PricingConfiguration
from .models import CashPayment, Parcel, ParcelImage, TrackingCounter
from . import tests as fixtures


class FinalizationTests(APITestCase):
    upload = fixtures.ParcelFlowTests.upload
    get_quote = fixtures.ParcelFlowTests.get_quote
    create = fixtures.ParcelFlowTests.create
    registered = fixtures.ParcelFlowTests.registered
    detail_url = fixtures.ParcelFlowTests.detail_url

    def setUp(self):
        fixtures.ParcelFlowTests.setUp(self)
        self.data.update(price_action='CONFIRM', payment_choice='UNPAID')

    def test_agent_adjusts_price_and_registers_cash_atomically(self):
        data = self.registered(price_action='MODIFY', final_amount='250.00', adjustment_reason='Accord avec le client',
            payment_choice='PAID', expected_total='250.00')
        self.assertEqual(data['total'], '250.00')
        self.assertEqual(data['payment_state'], 'PAID')
        self.assertEqual(data['payment']['amount'], data['total'])
        snapshot = data['pricing_snapshot']
        self.assertEqual(snapshot['calculated_amount'], '220.00')
        self.assertTrue(snapshot['finalization']['adjusted'])
        self.assertEqual(snapshot['finalization']['actor'], self.agent.pk)
        self.assertTrue(snapshot['finalization']['at'])
        self.assertEqual(CashPayment.objects.count(), 1)
        self.assertEqual(self.create(price_action='MODIFY', final_amount='250.00', adjustment_reason='Accord avec le client',
            payment_choice='PAID', expected_total='250.00').status_code, 200)
        self.assertEqual(Parcel.objects.count(), 1)
        self.assertEqual(CashPayment.objects.count(), 1)

    def test_explicit_choices_payment_amount_and_minimums(self):
        for changes in ({'price_action': 'MODIFY', 'final_amount': '199.99', 'adjustment_reason': 'Remise'},
                        {'price_action': 'MODIFY', 'final_amount': '250.00'},
                        {'price_action': 'CONFIRM', 'final_amount': '1.00'},
                        {'payment_choice': 'PAID'},
                        {'payment_choice': 'PAID', 'expected_total': '1.00'}):
            with self.subTest(changes=changes): self.assertEqual(self.create(**changes).status_code, 400)
        self.assertEqual(Parcel.objects.count(), 0)
        self.assertEqual(CashPayment.objects.count(), 0)
        self.assertIsNone(ParcelImage.objects.get(pk=self.image).parcel_id)
        self.assertEqual(TrackingCounter.objects.count(), 0)
        del self.data['payment_choice']
        self.assertEqual(self.create().status_code, 400)

    def test_forfait_adjustment_and_confirmed_unpaid(self):
        self.data.pop('actual_weight')
        self.data.update(pricing_type='FORFAIT', manual_amount='300.00')
        self.data.update(self.get_quote({'pricing_type': 'FORFAIT', 'delivery_mode': 'PICKUP', 'manual_amount': '300.00'}))
        self.assertEqual(self.create(price_action='MODIFY', final_amount='199.99', adjustment_reason='Remise').status_code, 400)
        p = self.registered(price_action='MODIFY', final_amount='220.00', adjustment_reason='Accord forfaitaire')
        self.assertIsNone(p['actual_weight'])
        self.assertEqual(p['pricing_snapshot']['calculated_amount'], '300.00')
        self.assertEqual(p['total'], '220.00')
        self.assertEqual(p['payment_state'], 'UNPAID')
        self.assertEqual(CashPayment.objects.count(), 0)

    def test_hub_can_adjust_but_cannot_bypass_collection_permissions(self):
        self.client.force_authenticate(self.hub_agent)
        self.data.update(origin_agency=self.origin.pk, image_ids=[self.upload()])
        self.assertEqual(self.create(price_action='MODIFY', final_amount='250.00', adjustment_reason='Accord',
            payment_choice='PAID', expected_total='250.00').status_code, 403)
        self.assertEqual(Parcel.objects.count(), 0)
        self.registered(price_action='MODIFY', final_amount='250.00', adjustment_reason='Accord')

    def test_changed_quote_never_creates_parcel_or_payment(self):
        config = PricingConfiguration.objects.get(pk=1)
        config.pickup_rate = Decimal('30'); config.revision += 1; config.save()
        response = self.create(payment_choice='PAID', expected_total='220.00')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data['error']['details']['quote']['final_amount'], '330.00')
        self.assertEqual(Parcel.objects.count(), 0)
        self.assertEqual(CashPayment.objects.count(), 0)
        self.data['quote_token'] = response.data['error']['details']['quote_token']
        self.registered(payment_choice='PAID', expected_total='330.00')

    def test_edit_preserves_agreed_price_until_explicitly_reopened(self):
        p = self.registered(price_action='MODIFY', final_amount='250.00', adjustment_reason='Accord')
        config = PricingConfiguration.objects.get(pk=1)
        config.pickup_rate = Decimal('35'); config.revision += 1; config.save()
        body = {key: value for key, value in self.data.items() if key not in ('price_action', 'payment_choice', 'quote_token')}
        body.update(version=p['version'], description='Description précisée')
        result = self.client.patch(self.detail_url(p), body, format='json')
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual(result.data['total'], '250.00')
        body.update(version=result.data['version'], actual_weight='20.000')
        result = self.client.patch(self.detail_url(p), body, format='json')
        self.assertEqual(result.status_code, 400)
        self.assertEqual(Parcel.objects.get().total, Decimal('250'))

    def test_payment_failure_rolls_back_entire_registration(self):
        with self.assertLogs('config.api_errors', level='ERROR'), patch('app.shipments.services.CashPayment.objects.create', side_effect=RuntimeError('test failure')):
            response = self.create(payment_choice='PAID', expected_total='220.00')
        self.assertEqual(response.status_code, 500)
        self.assertEqual(Parcel.objects.count(), 0)
        self.assertEqual(CashPayment.objects.count(), 0)
        self.assertIsNone(ParcelImage.objects.get(pk=self.image).parcel_id)
        self.assertEqual(TrackingCounter.objects.count(), 0)


    def test_paid_and_printed_adjustments_and_related_agency_edits_stay_locked(self):
        p = self.registered()
        body = {**self.edit_data_for(p), 'price_action': 'MODIFY', 'final_amount': '240.00', 'adjustment_reason': 'Accord'}
        self.client.force_authenticate(self.destination_agent)
        self.assertEqual(self.client.patch(self.detail_url(p), body, format='json').status_code, 403)
        self.client.force_authenticate(self.agent)
        issued = self.client.post(self.detail_url(p) + 'labels/', {'version': p['version']}, format='json')
        body['version'] = issued.data['parcel']['version']
        self.assertEqual(self.client.patch(self.detail_url(p), body, format='json').status_code, 403)
        self.client.force_authenticate(self.admin)
        collected = self.client.post(self.detail_url(p) + 'collect/', {'version': body['version'], 'expected_total': '220.00', 'collecting_agency': self.origin.pk}, format='json')
        body.update(version=collected.data['version'], reason='Demande Admin')
        self.assertEqual(self.client.patch(self.detail_url(p), body, format='json').status_code, 403)

    def edit_data_for(self, p):
        return {**fixtures.ParcelFlowTests.edit_data(self), 'version': p['version']}


    def test_hub_at_destination_can_record_cash_and_choices_are_required(self):
        choice = self.data.pop('price_action')
        self.assertEqual(self.create().status_code, 400)
        self.data['price_action'] = choice
        self.client.force_authenticate(self.hub_agent)
        self.data.update(origin_agency=self.origin.pk, destination_agency=self.hub.pk, image_ids=[self.upload()])
        p = self.registered(payment_choice='PAID', expected_total='220.00')
        self.assertEqual(p['payment']['collecting_agency'], self.hub.pk)
        self.assertFalse(p['pricing_snapshot']['finalization']['adjusted'])

    def test_agent_receives_no_history_but_admin_does(self):
        p = self.registered()
        self.assertNotIn('events', p)
        self.assertNotIn('events', self.client.get(self.detail_url(p)).data)
        self.client.force_authenticate(self.admin)
        self.assertTrue(self.client.get(self.detail_url(p)).data['events'])
        self.client.force_authenticate(self.destination_agent)
        self.assertNotIn('events', self.client.get(self.detail_url(p)).data)

    def test_paid_selection_requires_exact_total_without_receipt_checkbox(self):
        p = self.registered(payment_choice='PAID', expected_total='220.00')
        self.assertEqual(p['payment_state'], 'PAID')
        self.assertEqual(p['payment']['amount'], '220.00')
