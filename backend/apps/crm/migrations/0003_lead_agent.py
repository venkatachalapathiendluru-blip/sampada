from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("crm", "0002_customerfollowup_enquiry_leadassignment"),
    ]

    operations = [
        migrations.AddField(
            model_name="lead",
            name="agent",
            field=models.ForeignKey(
                blank=True,
                help_text="Owning agent. NULL means unassigned and visible only to administrative queues.",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="crm_leads",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
