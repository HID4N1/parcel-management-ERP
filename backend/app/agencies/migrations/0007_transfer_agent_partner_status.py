from collections import defaultdict

from django.db import migrations


def transfer_partner_status(apps, schema_editor):
    User = apps.get_model("users", "User")
    Agency = apps.get_model("agencies", "Agency")
    alias = schema_editor.connection.alias
    agents = defaultdict(list)
    orphan_ids = []
    invalid_role_ids = []
    for user_id, role, agency_id, is_partner in User.objects.using(alias).values_list(
        "id", "role", "agency_id", "is_partner"
    ).order_by("id"):
        if is_partner and agency_id is None:
            orphan_ids.append(user_id)
        if is_partner and role != "AGENT":
            invalid_role_ids.append(user_id)
        if role == "AGENT" and agency_id is not None:
            agents[agency_id].append((user_id, is_partner))
    conflicts = []
    updates = []
    for agency in Agency.objects.using(alias).all().order_by("id"):
        members = agents.get(agency.id, [])
        if not members:
            continue
        values = {flag for _, flag in members}
        if len(values) > 1 or (agency.is_partner and values == {False}):
            conflicts.append((agency.id, [user_id for user_id, _ in members]))
        elif values == {True} and not agency.is_partner:
            updates.append(agency.id)
    if orphan_ids or invalid_role_ids or conflicts:
        raise RuntimeError(
            "Partner status migration stopped. Flagged users without agency IDs: "
            f"{orphan_ids}; flagged non-agent IDs: {invalid_role_ids}; "
            f"conflicting agency/agent IDs: {conflicts}. Resolve legacy data and retry."
        )
    Agency.objects.using(alias).filter(id__in=updates).update(is_partner=True)


class Migration(migrations.Migration):
    dependencies = [
        ("agencies", "0006_agency_is_partner"),
        ("users", "0003_alter_user_options_user_phone_and_more"),
    ]
    operations = [migrations.RunPython(transfer_partner_status, migrations.RunPython.noop)]
