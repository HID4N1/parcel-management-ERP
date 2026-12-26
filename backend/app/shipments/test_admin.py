import uuid

from django.contrib import admin
from django.contrib.auth.models import Permission
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from app.agencies.models import Agency
from app.clients.models import Client
from app.users.models import User
from .models import CashPayment, LabelIssuance, Parcel, ParcelEvent, ParcelImage, TrackingCounter
from .services import agency_snapshot, client_snapshot


class ParcelAdminTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(email='admin@parcel-admin.test', password='StrongPass123!')
        self.origin = Agency.objects.create(city='Casablanca', country='MA', phone='+212612345678')
        self.destination = Agency.objects.create(city='Rabat', country='MA', phone='+212612345679')
        self.sender = Client.objects.create(first_name='Sara', last_name='Alaoui', phone='+212612345678',
                                            identity_number='PRIVATE-IDENTITY-123', created_by=self.user)
        self.recipient = Client.objects.create(first_name='Ali', last_name='Amrani', phone='+212612345679', created_by=self.user)
        self.parcel = self.make_parcel()
        self.image = ParcelImage.objects.create(parcel=self.parcel, uploaded_by=self.user, content=b'private-photo',
                                                content_type='image/jpeg', size=13)
        self.model_admin = admin.site._registry[Parcel]
        self.list_url = reverse('admin:shipments_parcel_changelist')
        self.detail_url = reverse('admin:shipments_parcel_change', args=[self.parcel.pk])
        self.image_url = reverse('admin:shipments_parcel_image', args=[self.image.pk])
        self.client.force_login(self.user)

    def make_parcel(self, **changes):
        data = dict(tracking_number=f'CDCA-{uuid.uuid4().hex[:10]}', submission_fingerprint='fingerprint',
                    sender=self.sender, recipient=self.recipient, sender_snapshot=client_snapshot(self.sender),
                    recipient_snapshot=client_snapshot(self.recipient), registration_agency=self.origin,
                    registered_by=self.user, origin_agency=self.origin, destination_agency=self.destination,
                    current_agency=self.origin, registration_snapshot=agency_snapshot(self.origin),
                    origin_snapshot=agency_snapshot(self.origin), destination_snapshot=agency_snapshot(self.destination),
                    delivery_mode='PICKUP', description='Vêtements', pricing_type='STANDARD', actual_weight='10',
                    billable_weight='10', total='200', currency='MAD', pricing_snapshot={'final_amount': '200'})
        return Parcel.objects.create(**(data | changes))

    def request(self, user=None):
        request = RequestFactory().get('/')
        request.user = user or self.user
        return request

    def staff(self, role, agency=None, parcel_permission=True):
        user = User.objects.create_user(email=f'{uuid.uuid4().hex}@parcel-admin.test', role=role, agency=agency, is_staff=True)
        if parcel_permission:
            user.user_permissions.add(Permission.objects.get(codename='view_parcel'))
        return user

    def test_list_search_filters_and_identity_privacy(self):
        paid = self.make_parcel(paid_at=timezone.now(), label_issued_at=timezone.now(), status='CANCELLED', pricing_type='FORFAIT', origin_agency=self.destination)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.parcel.tracking_number)
        self.assertContains(response, 'Sara Alaoui')
        self.assertNotContains(response, self.sender.identity_number)
        self.assertEqual(list(response.context['cl'].result_list), [paid, self.parcel])
        for query in (self.parcel.tracking_number, 'Sara Alaoui', 'Ali Amrani', self.sender.phone, self.recipient.phone):
            with self.subTest(query=query):
                count = 1 if query == self.parcel.tracking_number else 2
                self.assertEqual(self.client.get(self.list_url, {'q': query}).context['cl'].result_count, count)
        self.assertEqual(self.client.get(self.list_url, {'q': self.sender.identity_number}).context['cl'].result_count, 0)
        for params in ({'payment_state': 'PAID'}, {'payment_state': 'UNPAID'}, {'status__exact': 'CANCELLED'},
                       {'pricing_type__exact': 'FORFAIT'}, {'origin_agency__id__exact': self.destination.pk},
                       {'delivery_mode__exact': 'HOME_DELIVERY'}, {'created_at__gte': '2099-01-01T00:00:00+00:00'}):
            with self.subTest(params=params):
                expected = 1 if next(iter(params)) in ('payment_state', 'status__exact', 'pricing_type__exact', 'origin_agency__id__exact') else 0
                self.assertEqual(self.client.get(self.list_url, params).context['cl'].result_count, expected)

    def test_detail_shows_read_only_related_history_and_workflow(self):
        CashPayment.objects.create(parcel=self.parcel, amount=200, currency='MAD', collecting_agency=self.origin,
                                   agency_snapshot=agency_snapshot(self.origin), collector=self.user, collector_name='Collector')
        label = LabelIssuance.objects.create(parcel=self.parcel, actor=self.user, snapshot={'tracking_number': self.parcel.tracking_number})
        ParcelEvent.objects.create(parcel=self.parcel, actor=self.user, actor_name='Auditor', kind='CANCELLED', reason='Historical reason')
        self.image.archived = True
        self.image.save()
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Application Admin')
        self.assertContains(response, self.image_url)
        self.assertContains(response, 'Collector')
        self.assertContains(response, str(label.pk))
        self.assertContains(response, 'Historical reason')
        self.assertNotContains(response, 'name="_save"')
        self.assertFalse(response.context['adminform'].form.fields)
        for inline in response.context['inline_admin_formsets']:
            self.assertFalse(inline.has_add_permission)
            self.assertFalse(inline.has_change_permission)
            self.assertFalse(inline.has_delete_permission)

    def test_mutations_are_rejected_even_for_superuser(self):
        self.parcel.paid_at = timezone.now()
        self.parcel.label_issued_at = timezone.now()
        self.parcel.save()
        before = Parcel.objects.values().get(pk=self.parcel.pk)
        self.assertEqual(self.client.post(reverse('admin:shipments_parcel_add'), {}).status_code, 403)
        self.assertEqual(self.client.post(self.detail_url, {
            'status': 'DELIVERED', 'current_agency': self.destination.pk, 'paid_at': '', 'label_issued_at': '',
            'total': '1', 'pricing_type': 'FORFAIT', 'description': 'Tampered', 'sender': self.recipient.pk,
            'events-TOTAL_FORMS': '1', 'events-0-kind': 'DELIVERED', '_save': 'Save',
        }).status_code, 403)
        self.assertEqual(self.client.post(reverse('admin:shipments_parcel_delete', args=[self.parcel.pk])).status_code, 403)
        self.client.post(self.list_url, {'action': 'delete_selected', '_selected_action': [self.parcel.pk]})
        self.assertEqual(Parcel.objects.values().get(pk=self.parcel.pk), before)
        self.assertFalse(ParcelEvent.objects.exists())
        self.assertEqual(self.model_admin.get_actions(self.request()), {})

    def test_agency_visibility_and_role_checks_apply_to_detail_and_images(self):
        agent = self.staff('AGENT', self.destination)
        other_agency = Agency.objects.create(city='Fès', country='MA', phone='+212612345670', is_hub=True)
        stranger = self.staff('AGENT', other_agency)
        driver = self.staff('DRIVER')
        no_permission = self.staff('ADMIN', parcel_permission=False)
        for user, allowed in ((agent, True), (stranger, False), (driver, False), (no_permission, False)):
            with self.subTest(role=user.email):
                self.client.force_login(user)
                response = self.client.get(self.list_url)
                if allowed:
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.context['cl'].result_count, 1)
                    self.assertEqual(self.client.get(self.detail_url).status_code, 200)
                    self.assertEqual(self.client.get(self.image_url).status_code, 200)
                else:
                    self.assertIn(self.client.get(self.detail_url).status_code, (302, 403, 404))
                    self.assertIn(self.client.get(self.image_url).status_code, (403, 404))
                    if response.status_code == 200:
                        self.assertEqual(response.context['cl'].result_count, 0)
        self.destination.is_active = False
        self.destination.save()
        self.client.force_login(agent)
        self.assertEqual(self.client.get(self.image_url).status_code, 403)

    def test_private_image_uses_admin_session_and_rechecks_permissions(self):
        response = self.client.get(self.image_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b'private-photo')
        self.assertEqual(response['Content-Type'], 'image/jpeg')
        self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(self.client.post(self.image_url).status_code, 405)
        self.image.parcel = None
        self.image.save()
        self.assertEqual(self.client.get(self.image_url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(self.image_url).status_code, 302)

    def test_related_records_have_no_independent_write_surface(self):
        for model in (ParcelImage, CashPayment, LabelIssuance, ParcelEvent, TrackingCounter):
            self.assertNotIn(model, admin.site._registry)
        for inline in self.model_admin.get_inline_instances(self.request(), self.parcel):
            self.assertFalse(inline.has_add_permission(self.request(), self.parcel))
            self.assertFalse(inline.has_change_permission(self.request(), self.parcel))
            self.assertFalse(inline.has_delete_permission(self.request(), self.parcel))

    def test_pagination_and_related_loading(self):
        for _ in range(26):
            self.make_parcel()
        response = self.client.get(self.list_url)
        self.assertEqual(len(response.context['cl'].result_list), 25)
        self.assertEqual(len(self.client.get(self.list_url, {'p': 2}).context['cl'].result_list), 2)
        with self.assertNumQueries(1):
            parcels = list(self.model_admin.get_queryset(self.request()).select_related(*self.model_admin.list_select_related))
            for parcel in parcels:
                for field in self.model_admin.list_display:
                    if hasattr(self.model_admin, field):
                        getattr(self.model_admin, field)(parcel)
                    else:
                        str(getattr(parcel, field))
