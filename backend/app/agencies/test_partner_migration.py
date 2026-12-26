from importlib import import_module

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


transfer = import_module("app.agencies.migrations.0007_transfer_agent_partner_status").transfer_partner_status


class PartnerMigrationTests(TransactionTestCase):
    migrate_from = [("agencies", "0006_agency_is_partner"), ("users", "0003_alter_user_options_user_phone_and_more")]
    migrate_to = [("agencies", "0007_transfer_agent_partner_status"), ("users", "0004_remove_user_is_partner")]

    def setUp(self):
        executor = MigrationExecutor(connection)
        self.latest_targets = executor.loader.graph.leaf_nodes()
        executor.migrate(self.migrate_from)
        state = executor.loader.project_state(self.migrate_from)
        self.Agency = state.apps.get_model("agencies", "Agency")
        self.User = state.apps.get_model("users", "User")
        self.apps = state.apps
        self.agency = self.Agency.objects.create(name="Agence Rabat", country="MA", city="Rabat", address="Rue", phone="+212612345678")

    def tearDown(self):
        self.User.objects.all().delete()
        self.Agency.objects.all().delete()
        # Restore every app rolled back through agency/user dependencies, including shipments.
        MigrationExecutor(connection).migrate(self.latest_targets)

    def run_transfer(self):
        with connection.schema_editor() as editor:
            transfer(self.apps, editor)

    def agent(self, email, partner, agency=None):
        return self.User.objects.create(email=email, role="AGENT", agency=self.agency if agency is None else agency, is_partner=partner)

    def test_consistent_flags_transfer_and_existing_true_preserved(self):
        first = self.agent("one@test.example", True)
        second = self.agent("two@test.example", True)
        self.run_transfer()
        self.agency.refresh_from_db()
        self.assertTrue(self.agency.is_partner)
        self.assertEqual({first.agency_id, second.agency_id}, {self.agency.pk})
        self.run_transfer()
        self.assertTrue(self.Agency.objects.get(pk=self.agency.pk).is_partner)

    def test_conflicting_agent_flags_report_ids_and_leave_agency_unchanged(self):
        first = self.agent("one@test.example", True)
        second = self.agent("two@test.example", False)
        with self.assertRaisesRegex(RuntimeError, rf"{self.agency.pk}.*{first.pk}.*{second.pk}"):
            self.run_transfer()
        self.assertFalse(self.Agency.objects.get(pk=self.agency.pk).is_partner)

    def test_flagged_user_without_agency_reports_id(self):
        user = self.User.objects.create(email="orphan@test.example", role="AGENT", is_partner=True)
        with self.assertRaisesRegex(RuntimeError, rf"without agency IDs: \[{user.pk}\]"):
            self.run_transfer()

    def test_existing_agency_true_conflicts_with_false_agents(self):
        self.Agency.objects.filter(pk=self.agency.pk).update(is_partner=True)
        agent = self.agent("one@test.example", False)
        with self.assertRaisesRegex(RuntimeError, rf"{self.agency.pk}.*{agent.pk}"):
            self.run_transfer()
        self.assertTrue(self.Agency.objects.get(pk=self.agency.pk).is_partner)

    def test_flagged_nonagent_reports_id(self):
        user = self.User.objects.create(email="driver@test.example", role="DRIVER", is_partner=True)
        with self.assertRaisesRegex(RuntimeError, rf"flagged non-agent IDs: \[{user.pk}\]"):
            self.run_transfer()
