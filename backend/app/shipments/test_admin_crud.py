"""HTTP integration coverage using only Django's disposable test database."""
import io
import json
from decimal import Decimal

from PIL import Image
from django.apps import apps
from django.contrib import admin
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from app.agencies.models import Agency
from app.billing.models import PricingConfiguration
from app.clients.models import Client
from app.transport.models import Vehicle
from app.users.models import User
from .models import CashPayment, LabelIssuance, Parcel, ParcelEvent, ParcelImage, TrackingCounter
from .services import agency_snapshot, client_snapshot


class AdminCrudTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Superuser rights must be independent of the ColisDex ADMIN role.
        cls.user = User.objects.create_superuser('crud@admin.test', 'StrongPass123!')
        User.objects.filter(pk=cls.user.pk).update(role='DRIVER')
        cls.user.refresh_from_db()
        cls.origin = Agency.objects.create(city='Rabat', country='MA', address='Rue 1', phone='+212612345678')
        cls.destination = Agency.objects.create(city='Fes', country='MA', address='Rue 2', phone='+212612345679')
        cls.sender = Client.objects.create(first_name='Sender', last_name='Test', phone='+212612345678', created_by=cls.user)
        cls.recipient = Client.objects.create(first_name='Recipient', last_name='Test', phone='+212612345679', created_by=cls.user)
        cls.parcel = Parcel.objects.create(
            tracking_number='TEST-PARCEL', submission_fingerprint='test', sender=cls.sender, recipient=cls.recipient,
            sender_snapshot=client_snapshot(cls.sender), recipient_snapshot=client_snapshot(cls.recipient),
            registration_agency=cls.origin, registered_by=cls.user, origin_agency=cls.origin,
            destination_agency=cls.destination, current_agency=cls.origin,
            registration_snapshot=agency_snapshot(cls.origin), origin_snapshot=agency_snapshot(cls.origin),
            destination_snapshot=agency_snapshot(cls.destination), delivery_mode='PICKUP', description='Test',
            pricing_type='FORFAIT', total='200', pricing_snapshot={'final_amount': '200'},
        )

    def setUp(self):
        self.client.force_login(self.user)

    def url(self, model, operation, obj=None):
        opts = model._meta
        return reverse(f'admin:{opts.app_label}_{opts.model_name}_{operation}', args=[obj.pk] if obj else [])

    def assert_redirect(self, response):
        errors = None
        if response.context:
            errors = response.context.get('errors') or response.context.get('adminform')
        self.assertEqual(response.status_code, 302, errors)

    def delete(self, obj, bulk=False):
        model = type(obj)
        if bulk:
            url = self.url(model, 'changelist')
            data = {'action': 'delete_selected', '_selected_action': [obj.pk]}
            confirmation = self.client.post(url, data)
            self.assertEqual(confirmation.status_code, 200)
            self.assertContains(confirmation, 'name="post"')
            self.assertTrue(model.objects.filter(pk=obj.pk).exists())
            self.assert_redirect(self.client.post(url, data | {'post': 'yes'}))
        else:
            url = self.url(model, 'delete', obj)
            self.assertContains(self.client.get(url), 'name="post"')
            self.assertTrue(model.objects.filter(pk=obj.pk).exists())
            self.assert_redirect(self.client.post(url, {'post': 'yes'}))
        self.assertFalse(model.objects.filter(pk=obj.pk).exists())

    def image_upload(self):
        stream = io.BytesIO()
        Image.new('RGB', (2, 2), 'red').save(stream, format='PNG')
        return SimpleUploadedFile('evidence.png', stream.getvalue(), content_type='image/png')

    def cases(self):
        return [
            (Agency, {'name': 'Custom agency', 'country': 'MA', 'city': 'Tanger', 'address': 'Rue 3', 'phone': '+212612345670'}, 'name', 'Corrected name'),
            (Client, {'first_name': 'Admin', 'last_name': 'Client', 'phone': '+212612345671', 'created_by': self.user.pk}, 'first_name', 'Corrected'),
            (Vehicle, {'registration_number': 'TEST-CRUD'}, 'registration_number', 'TEST-EDITED'),
            (PricingConfiguration, {'pickup_rate': '20', 'home_delivery_rate': '30', 'weight_tolerance': '0.5', 'minimum_billable_weight': '10', 'minimum_standard_price': '200', 'minimum_forfait_price': '200', 'revision': '1'}, 'revision', 7),
            (TrackingCounter, {'prefix': 'ZZ', 'day': '2026-12-26', 'sequence': 9}, 'sequence', 10),
            (CashPayment, {'parcel': self.parcel.pk, 'amount': '200', 'currency': 'MAD', 'collecting_agency': self.origin.pk, 'agency_snapshot': '{"name":"Test"}', 'collector': self.user.pk, 'collector_name': 'Collector'}, 'amount', '123.45'),
            (ParcelEvent, {'parcel': self.parcel.pk, 'actor': self.user.pk, 'actor_name': 'Actor', 'kind': 'REGISTERED', 'before': '{"status":"before"}', 'after': '{"status":"after"}'}, 'kind', 'CORRECTED'),
            (LabelIssuance, {'parcel': self.parcel.pk, 'actor': self.user.pk, 'snapshot': '{"tracking":"test"}'}, 'snapshot', '{"tracking":"corrected"}'),
            (ParcelImage, {'parcel': self.parcel.pk, 'uploaded_by': self.user.pk}, 'archived', True),
        ]

    def test_registered_models_http_crud_individual_and_bulk(self):
        project_models = {m for config in apps.get_app_configs() if config.name.startswith('app.') for m in config.get_models()}
        self.assertEqual(len(project_models), 11)
        self.assertTrue(project_models.issubset(admin.site._registry))
        for model, data, field, value in self.cases():
            for bulk in (False, True):
                with self.subTest(model=model.__name__, bulk=bulk):
                    if model is PricingConfiguration and model.objects.exists():
                        self.delete(model.objects.get())
                    before = set(model.objects.values_list('pk', flat=True))
                    create_data = data.copy()
                    if model is ParcelImage:
                        create_data['upload'] = self.image_upload()
                    self.assertEqual(self.client.get(self.url(model, 'add')).status_code, 200)
                    self.assert_redirect(self.client.post(self.url(model, 'add'), create_data))
                    obj = model.objects.exclude(pk__in=before).get()
                    if model is Agency:
                        self.assertEqual(obj.name, data['name'])
                    if model is ParcelImage:
                        self.assertTrue(bytes(obj.content).startswith(b'\x89PNG'))
                        self.assertEqual(obj.size, len(obj.content))
                    self.assertEqual(self.client.get(self.url(model, 'change', obj)).status_code, 200)
                    edit_data = data | {field: value}
                    if model is ParcelImage:
                        edit_data |= {'content_type': obj.content_type, 'size': obj.size}
                    self.assert_redirect(self.client.post(self.url(model, 'change', obj), edit_data))
                    obj.refresh_from_db()
                    actual = getattr(obj, field)
                    expected = json.loads(value) if field == 'snapshot' else Decimal(value) if field == 'amount' else value
                    self.assertEqual(actual, expected)
                    self.assertEqual(self.client.get(self.url(model, 'changelist')).status_code, 200)
                    self.delete(obj, bulk)

    def parcel_data(self, tracking='ADMIN-CREATED'):
        data = {}
        for field in Parcel._meta.fields:
            if not field.editable or field.primary_key:
                continue
            value = field.value_from_object(self.parcel)
            if value is None:
                value = ''
            elif field.get_internal_type() == 'JSONField':
                value = json.dumps(value)
            data[field.name] = value
        data['admin_tracking_number'] = tracking
        # Existing inlines are inspection links; Django still requires management forms.
        for prefix in ('images', 'payment', 'labels', 'events'):
            data[f'{prefix}-TOTAL_FORMS'] = 0
            data[f'{prefix}-INITIAL_FORMS'] = 0
        return data

    def test_parcel_add_edit_locks_tracking_and_both_deletion_methods(self):
        for bulk in (False, True):
            data = self.parcel_data()
            self.assert_redirect(self.client.post(self.url(Parcel, 'add'), data))
            obj = Parcel.objects.get(tracking_number='ADMIN-CREATED')
            self.assertTrue(obj.submission_fingerprint)
            edit = data | {'admin_tracking_number': 'CORRECTED', 'status': 'DELIVERED', 'current_agency': self.destination.pk,
                           'total': '1.00', 'paid_at_0': '2026-12-26', 'paid_at_1': '10:00:00',
                           'label_issued_at_0': '2026-12-26', 'label_issued_at_1': '11:00:00'}
            self.assert_redirect(self.client.post(self.url(Parcel, 'change', obj), edit))
            obj.refresh_from_db()
            self.assertEqual((obj.status, obj.current_agency_id, obj.total, obj.tracking_number), ('DELIVERED', self.destination.pk, Decimal('1'), 'CORRECTED'))
            self.assertIsNotNone(obj.paid_at)
            self.assertIsNotNone(obj.label_issued_at)
            edit |= {'status': 'REGISTERED', 'paid_at_0': '', 'paid_at_1': '', 'label_issued_at_0': '', 'label_issued_at_1': ''}
            self.assert_redirect(self.client.post(self.url(Parcel, 'change', obj), edit))
            obj.refresh_from_db()
            self.assertIsNone(obj.paid_at)
            self.assertIsNone(obj.label_issued_at)
            # Application model guard and admin tracking uniqueness still work.
            obj.tracking_number = 'ILLEGAL-APPLICATION-CHANGE'
            with self.assertRaises(ValidationError):
                obj.save()
            obj.refresh_from_db()
            duplicate = self.client.post(self.url(Parcel, 'change', obj), edit | {'admin_tracking_number': self.parcel.tracking_number})
            self.assertEqual(duplicate.status_code, 200)
            self.assertIn('admin_tracking_number', duplicate.context['adminform'].form.errors)
            self.delete(obj, bulk)

    def test_protected_dependencies_require_their_own_confirmation(self):
        image = ParcelImage.objects.create(parcel=self.parcel, uploaded_by=self.user, content=b'private', content_type='image/png', size=7)
        payment = CashPayment.objects.create(parcel=self.parcel, amount=200, currency='MAD', collecting_agency=self.origin,
                                             collector=self.user, collector_name='Collector', agency_snapshot={})
        event = ParcelEvent.objects.create(parcel=self.parcel, actor=self.user, actor_name='Actor', kind='TEST')
        label = LabelIssuance.objects.create(parcel=self.parcel, actor=self.user, snapshot={})
        for model, obj in ((Parcel, self.parcel), (Agency, self.origin), (Client, self.sender), (User, self.user)):
            for bulk in (False, True):
                response = (self.client.post(self.url(model, 'changelist'), {'action': 'delete_selected', '_selected_action': [obj.pk], 'post': 'yes'})
                            if bulk else self.client.post(self.url(model, 'delete', obj), {'post': 'yes'}))
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['protected'])
                self.assertContains(response, 'Protected dependencies must be removed explicitly')
                self.assertNotContains(response, 'name="post"')
                self.assertTrue(model.objects.filter(pk=obj.pk).exists())
        for obj in (image, payment, event, label):
            confirmation = self.client.get(self.url(Parcel, 'delete', self.parcel))
            self.assertContains(confirmation, self.url(type(obj), 'change', obj))
            self.delete(obj)
        self.assertEqual(self.client.get(reverse('admin:shipments_parcelimage_content', args=[image.pk])).status_code, 404)
        self.delete(self.parcel, bulk=True)
        self.delete(self.sender)
        self.delete(self.origin)

    def test_pricing_recreation_uses_id_one_and_database_constraints_remain(self):
        config = PricingConfiguration.objects.get(pk=1)
        self.delete(config)
        model, data, _, _ = next(case for case in self.cases() if case[0] is PricingConfiguration)
        self.assert_redirect(self.client.post(self.url(model, 'add'), data))
        self.assertEqual(PricingConfiguration.objects.get().pk, 1)
        self.assertEqual(self.client.get(self.url(model, 'add')).status_code, 403)
        with self.assertRaises(IntegrityError), transaction.atomic():
            PricingConfiguration.objects.create(pk=2)

    def test_staff_permissions_and_business_guards_remain(self):
        staff = User.objects.create_user('staff@admin.test', is_staff=True, role='ADMIN')
        self.client.force_login(staff)
        for model in (Agency, User, Client, Vehicle, PricingConfiguration, Parcel, ParcelImage, CashPayment, LabelIssuance, ParcelEvent, TrackingCounter):
            self.assertEqual(self.client.get(self.url(model, 'changelist')).status_code, 403)
            self.assertEqual(self.client.post(self.url(model, 'add'), {}).status_code, 403)
        staff.user_permissions.add(*Permission.objects.filter(content_type__app_label='shipments'))
        for model in (Parcel, ParcelImage, CashPayment, LabelIssuance, ParcelEvent, TrackingCounter):
            self.assertEqual(self.client.post(self.url(model, 'add'), {}).status_code, 403)
        self.assertEqual(self.client.post(self.url(Parcel, 'change', self.parcel), {'status': 'CANCELLED'}).status_code, 403)
        self.assertEqual(self.client.post(self.url(Parcel, 'delete', self.parcel), {'post': 'yes'}).status_code, 403)
        response = self.client.get(self.url(Parcel, 'changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('delete_selected', response.context['cl'].model_admin.get_actions(response.wsgi_request))
        # Ordinary staff keep explicitly assigned Django model permissions.
        staff.user_permissions.add(Permission.objects.get(codename='add_vehicle'))
        self.assert_redirect(self.client.post(self.url(Vehicle, 'add'), {'registration_number': 'STAFF-ALLOWED'}))
        self.origin.is_active = False
        self.origin.save()
        with self.assertRaises(ValidationError):
            User.objects.create_user('inactive@admin.test', role='AGENT', agency=self.origin)
        self.assertNotIn('_validate_agency_assignment', self.user.__dict__)

    def test_private_image_content_and_replacement_and_orphan_upload_deletion(self):
        image = ParcelImage.objects.create(uploaded_by=self.user, content=b'old-private', content_type='image/png', size=11)
        url = reverse('admin:shipments_parcelimage_content', args=[image.pk])
        response = self.client.get(url)
        self.assertEqual(response.content, b'old-private')
        self.assertIn('private', response['Cache-Control'])
        self.assertEqual(response['Content-Disposition'], 'attachment')
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assert_redirect(self.client.post(self.url(ParcelImage, 'change', image), {'uploaded_by': self.user.pk, 'upload': self.image_upload()}))
        image.refresh_from_db()
        self.assertNotEqual(bytes(image.content), b'old-private')
        self.assertEqual(image.size, len(image.content))
        staff = User.objects.create_user('image-staff@admin.test', role='ADMIN', is_staff=True)
        self.client.force_login(staff)
        self.assertIn(self.client.get(url).status_code, (403, 404))
        self.client.force_login(self.user)
        self.delete(image, bulk=True)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_user_edit_secure_password_change_and_deletion(self):
        for bulk in (False, True):
            add = {'email': 'new@admin.test', 'role': 'DRIVER', 'usable_password': 'true', 'password1': 'StrongPass123!', 'password2': 'StrongPass123!'}
            self.assert_redirect(self.client.post(self.url(User, 'add'), add))
            obj = User.objects.get(email=add['email'])
            response = self.client.get(self.url(User, 'change', obj))
            self.assertIsInstance(response.context['adminform'].form.fields['password'], ReadOnlyPasswordHashField)
            self.assert_redirect(self.client.post(self.url(User, 'change', obj), {'email': obj.email, 'role': obj.role, 'first_name': 'Edited', 'phone': '+212612345670', 'date_joined_0': '2026-12-26', 'date_joined_1': '10:00:00', 'is_active': 'on', 'password': 'forged-hash'}))
            obj.refresh_from_db()
            self.assertEqual(obj.first_name, 'Edited')
            self.assertTrue(obj.check_password('StrongPass123!'))
            self.assert_redirect(self.client.post(reverse('admin:auth_user_password_change', args=[obj.pk]), {'password1': 'OtherStrongPass456!', 'password2': 'OtherStrongPass456!', 'usable_password': 'true'}))
            obj.refresh_from_db()
            self.assertTrue(obj.check_password('OtherStrongPass456!'))
            self.delete(obj, bulk)

    def test_admin_exceptions_do_not_change_superuser_api_rules(self):
        api = APIClient()
        api.force_authenticate(self.user)
        parcel_url = f'/api/v1/parcels/{self.parcel.pk}/'
        # DRIVER cannot use parcel APIs even when it is a Django superuser.
        self.assertEqual(api.get(parcel_url).status_code, 403)
        User.objects.filter(pk=self.user.pk).update(role='ADMIN')
        self.user.refresh_from_db()
        for url in (parcel_url, f'/api/v1/clients/{self.sender.pk}/',
                    f'/api/v1/agencies/{self.origin.pk}/', f'/api/v1/users/{self.user.pk}/',
                    '/api/v1/pricing/configuration/'):
            self.assertEqual(api.delete(url).status_code, 405)
        # The AGENT print lock applies to superusers in the application too.
        User.objects.filter(pk=self.user.pk).update(role='AGENT', agency=self.origin)
        self.user.refresh_from_db()
        self.parcel.label_issued_at = timezone.now()
        self.parcel.save()
        self.assertEqual(api.patch(parcel_url, {'version': self.parcel.version}, format='json').status_code, 403)
        self.parcel.refresh_from_db()
        self.assertEqual(self.parcel.status, 'REGISTERED')
        self.assertEqual(self.parcel.total, Decimal('200'))
