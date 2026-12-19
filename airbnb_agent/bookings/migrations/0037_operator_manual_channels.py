import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("bookings", "0036_operator_routing")]
    operations = [
        migrations.CreateModel(
            name="OperatorManualChannels",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sms", models.BooleanField(default=False)),
                ("whatsapp", models.BooleanField(default=False)),
                ("preferences", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,
                                                      related_name="manual", to="bookings.operatorpreferences")),
            ],
        ),
    ]
