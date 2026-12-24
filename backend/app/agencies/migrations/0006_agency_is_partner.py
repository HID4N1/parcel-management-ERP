from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("agencies", "0005_agency_phone_required")]
    operations = [migrations.AddField(model_name="agency", name="is_partner", field=models.BooleanField(default=False))]
