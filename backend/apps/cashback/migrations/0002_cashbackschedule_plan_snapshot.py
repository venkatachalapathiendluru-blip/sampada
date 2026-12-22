from django.db import migrations, models


def snapshot_existing(apps, schema_editor):
    CashbackSchedule = apps.get_model("cashback", "CashbackSchedule")
    for schedule in CashbackSchedule.objects.select_related("plan"):
        schedule.plan_version = schedule.plan.version
        schedule.plan_percentage = schedule.plan.proposed_total_percentage
        schedule.save(update_fields=["plan_version", "plan_percentage"])


class Migration(migrations.Migration):
    dependencies = [
        ("cashback", "0001_initial"),
        ("compliance", "0006_cashbackplan_versioning_and_term_freeze"),
    ]

    operations = [
        migrations.AddField(
            model_name="cashbackschedule",
            name="plan_version",
            field=models.PositiveIntegerField(default=1),
        ),
        migrations.AddField(
            model_name="cashbackschedule",
            name="plan_percentage",
            field=models.DecimalField(decimal_places=3, default=100, max_digits=7),
        ),
        migrations.RunPython(snapshot_existing, migrations.RunPython.noop),
    ]
