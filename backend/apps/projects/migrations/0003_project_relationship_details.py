from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0002_alter_project_options_project_display_order_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="project",
            name="relationship_type",
            field=models.CharField(
                choices=[
                    ("COMPANY_OWNED", "EDR-owned inventory"),
                    ("DEVELOPER_PARTNERSHIP", "Developer partnership"),
                    ("MARKETING_ONLY", "Marketing-only introduction"),
                    ("PENDING_REVIEW", "Ownership relationship being confirmed"),
                ],
                default="PENDING_REVIEW",
                help_text="How EDR is related to the actual property owner or seller.",
                max_length=32,
            ),
        ),
        migrations.AddField(
            model_name="project",
            name="legal_owner_name",
            field=models.CharField(
                blank=True,
                help_text="Actual legal owner, landowner or developer. Do not use EDR unless legally accurate.",
                max_length=180,
            ),
        ),
        migrations.AddField(
            model_name="project",
            name="seller_name",
            field=models.CharField(
                blank=True,
                help_text="Legal seller named in the applicable sale documentation.",
                max_length=180,
            ),
        ),
        migrations.AddField(
            model_name="project",
            name="edr_role",
            field=models.CharField(
                blank=True,
                help_text="Customer-facing description of EDR's role for this project.",
                max_length=180,
            ),
        ),
    ]
