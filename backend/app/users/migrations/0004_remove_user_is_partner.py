from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0003_alter_user_options_user_phone_and_more"),
        ("agencies", "0007_transfer_agent_partner_status"),
    ]
    operations = [migrations.RemoveField(model_name="user", name="is_partner")]
