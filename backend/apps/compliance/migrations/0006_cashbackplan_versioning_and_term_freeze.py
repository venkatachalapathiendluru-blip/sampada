import importlib
import uuid

from django.db import migrations, models
import django.db.models.deletion


def _legacy_trigger_module():
    return importlib.import_module(
        "apps.compliance.migrations.0003_install_approval_triggers"
    )


def reinstall_legacy_triggers(apps, schema_editor):
    vendor = schema_editor.connection.vendor
    module = _legacy_trigger_module()
    if vendor == "sqlite":
        statements = module.SQLITE_FORWARD
    elif vendor == "postgresql":
        statements = module.POSTGRES_FORWARD
    else:
        return
    for statement in statements:
        schema_editor.execute(statement)


SQLITE_FREEZE = [
    "DROP TRIGGER IF EXISTS compliance_cashbackplan_terms_frozen;",
    "DROP TRIGGER IF EXISTS compliance_cashbackplan_no_delete;",
    """
    CREATE TRIGGER compliance_cashbackplan_terms_frozen
    BEFORE UPDATE ON compliance_cashbackplan
    FOR EACH ROW WHEN (
        (
            OLD.status <> 'DRAFT'
            OR EXISTS (
                SELECT 1 FROM compliance_approvalrecord
                WHERE cashback_plan_id = OLD.id
            )
        )
        AND (
            NEW.duration_months <> OLD.duration_months
            OR NEW.cooling_period_months <> OLD.cooling_period_months
            OR NEW.payout_months <> OLD.payout_months
            OR NEW.proposed_total_percentage <> OLD.proposed_total_percentage
        )
    )
    BEGIN SELECT RAISE(ABORT, 'approved cashback plan terms are immutable'); END;
    """,
    """
    CREATE TRIGGER compliance_cashbackplan_no_delete
    BEFORE DELETE ON compliance_cashbackplan
    FOR EACH ROW WHEN (
        OLD.status <> 'DRAFT'
        OR EXISTS (
            SELECT 1 FROM compliance_approvalrecord
            WHERE cashback_plan_id = OLD.id
        )
    )
    BEGIN SELECT RAISE(ABORT, 'approved cashback plan versions cannot be deleted'); END;
    """,
]

POSTGRES_FREEZE = [
    """
    CREATE OR REPLACE FUNCTION compliance_cashbackplan_terms_frozen() RETURNS trigger AS $$
    BEGIN
        IF (
            OLD.status <> 'DRAFT'
            OR EXISTS (
                SELECT 1 FROM compliance_approvalrecord
                WHERE cashback_plan_id = OLD.id
            )
        ) AND (
            NEW.duration_months <> OLD.duration_months
            OR NEW.cooling_period_months <> OLD.cooling_period_months
            OR NEW.payout_months <> OLD.payout_months
            OR NEW.proposed_total_percentage <> OLD.proposed_total_percentage
        ) THEN
            RAISE EXCEPTION 'approved cashback plan terms are immutable';
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """,
    """
    CREATE OR REPLACE FUNCTION compliance_cashbackplan_no_delete() RETURNS trigger AS $$
    BEGIN
        IF (
            OLD.status <> 'DRAFT'
            OR EXISTS (
                SELECT 1 FROM compliance_approvalrecord
                WHERE cashback_plan_id = OLD.id
            )
        ) THEN
            RAISE EXCEPTION 'approved cashback plan versions cannot be deleted';
        END IF;
        RETURN OLD;
    END;
    $$ LANGUAGE plpgsql;
    """,
    "DROP TRIGGER IF EXISTS compliance_cashbackplan_terms_frozen ON compliance_cashbackplan;",
    "DROP TRIGGER IF EXISTS compliance_cashbackplan_no_delete ON compliance_cashbackplan;",
    "CREATE TRIGGER compliance_cashbackplan_terms_frozen BEFORE UPDATE ON compliance_cashbackplan "
    "FOR EACH ROW EXECUTE FUNCTION compliance_cashbackplan_terms_frozen();",
    "CREATE TRIGGER compliance_cashbackplan_no_delete BEFORE DELETE ON compliance_cashbackplan "
    "FOR EACH ROW EXECUTE FUNCTION compliance_cashbackplan_no_delete();",
]

SQLITE_DROP_FREEZE = [
    "DROP TRIGGER IF EXISTS compliance_cashbackplan_terms_frozen;",
    "DROP TRIGGER IF EXISTS compliance_cashbackplan_no_delete;",
]

POSTGRES_DROP_FREEZE = [
    "DROP TRIGGER IF EXISTS compliance_cashbackplan_terms_frozen ON compliance_cashbackplan;",
    "DROP TRIGGER IF EXISTS compliance_cashbackplan_no_delete ON compliance_cashbackplan;",
    "DROP FUNCTION IF EXISTS compliance_cashbackplan_terms_frozen();",
    "DROP FUNCTION IF EXISTS compliance_cashbackplan_no_delete();",
]


def install_freeze_triggers(apps, schema_editor):
    vendor = schema_editor.connection.vendor
    if vendor == "sqlite":
        statements = SQLITE_FREEZE
    elif vendor == "postgresql":
        statements = POSTGRES_FREEZE
    else:
        return
    reinstall_legacy_triggers(apps, schema_editor)
    for statement in statements:
        schema_editor.execute(statement)


def remove_freeze_triggers(apps, schema_editor):
    vendor = schema_editor.connection.vendor
    if vendor == "sqlite":
        statements = SQLITE_DROP_FREEZE
    elif vendor == "postgresql":
        statements = POSTGRES_DROP_FREEZE
    else:
        return
    for statement in statements:
        schema_editor.execute(statement)


def assign_plan_versions(apps, schema_editor):
    CashbackPlan = apps.get_model("compliance", "CashbackPlan")
    for plan in CashbackPlan.objects.order_by("created_at", "pk"):
        if plan.family_id is None:
            plan.family_id = uuid.uuid4()
            plan.version = 1
            plan.save(update_fields=["family_id", "version"])


def noop(apps, schema_editor):
    return


class Migration(migrations.Migration):
    dependencies = [
        ("compliance", "0005_reinstall_activation_triggers"),
    ]

    operations = [
        migrations.RunPython(reinstall_legacy_triggers, reinstall_legacy_triggers),
        migrations.AddField(
            model_name="cashbackplan",
            name="family_id",
            field=models.UUIDField(db_index=True, editable=False, null=True),
        ),
        migrations.AddField(
            model_name="cashbackplan",
            name="version",
            field=models.PositiveIntegerField(default=1),
        ),
        migrations.AddField(
            model_name="cashbackplan",
            name="supersedes",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="superseded_by",
                to="compliance.cashbackplan",
            ),
        ),
        migrations.RunPython(assign_plan_versions, noop),
        migrations.AlterField(
            model_name="cashbackplan",
            name="family_id",
            field=models.UUIDField(db_index=True, default=uuid.uuid4, editable=False),
        ),
        migrations.AddConstraint(
            model_name="cashbackplan",
            constraint=models.UniqueConstraint(
                fields=("family_id", "version"), name="unique_plan_family_version"
            ),
        ),
        migrations.RunPython(install_freeze_triggers, remove_freeze_triggers),
    ]
