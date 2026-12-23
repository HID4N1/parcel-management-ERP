from django.db import migrations, models
from django.utils import timezone


class Migration(migrations.Migration):
    dependencies = [("agencies", "0002_agency_adresse_agency_lat_agency_long_agency_phone")]

    operations = [
        migrations.RenameField(model_name="agency", old_name="adresse", new_name="address"),
        migrations.AlterField(model_name="agency", name="address", field=models.CharField(max_length=255)),
        migrations.AddField(model_name="agency", name="country", field=models.CharField(default="", max_length=2), preserve_default=False),
        migrations.AddField(model_name="agency", name="city", field=models.CharField(default="", max_length=150), preserve_default=False),
        migrations.AddField(model_name="agency", name="is_hub", field=models.BooleanField(default=False)),
        migrations.AddField(model_name="agency", name="is_active", field=models.BooleanField(default=True)),
        migrations.AddField(model_name="agency", name="created_at", field=models.DateTimeField(default=timezone.now, auto_now_add=True), preserve_default=False),
        migrations.AddField(model_name="agency", name="updated_at", field=models.DateTimeField(default=timezone.now, auto_now=True), preserve_default=False),
    ]
