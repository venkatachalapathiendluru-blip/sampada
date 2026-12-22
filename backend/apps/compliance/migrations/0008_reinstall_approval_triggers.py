import importlib

from django.db import migrations


def reinstall_triggers(apps, schema_editor):
    module = importlib.import_module("apps.compliance.migrations.0003_install_approval_triggers")
    statements = {
        "sqlite": module.SQLITE_FORWARD,
        "postgresql": module.POSTGRES_FORWARD,
    }.get(schema_editor.connection.vendor, [])
    for statement in statements:
        schema_editor.execute(statement)
    freeze = importlib.import_module("apps.compliance.migrations.0006_cashbackplan_versioning_and_term_freeze")
    freeze.install_freeze_triggers(apps, schema_editor)
    if schema_editor.connection.vendor == "sqlite":
        schema_editor.execute("DROP TRIGGER IF EXISTS compliance_cashbackplan_terms_frozen;")
        schema_editor.execute("""
            CREATE TRIGGER compliance_cashbackplan_terms_frozen
            BEFORE UPDATE ON compliance_cashbackplan
            FOR EACH ROW WHEN (OLD.status <> 'DRAFT' OR EXISTS (
                SELECT 1 FROM compliance_approvalrecord WHERE cashback_plan_id = OLD.id
            )) AND (
                NEW.duration_months <> OLD.duration_months OR NEW.cooling_period_months <> OLD.cooling_period_months
                OR NEW.payout_months <> OLD.payout_months OR NEW.proposed_total_percentage <> OLD.proposed_total_percentage
                OR NEW.minimum_purchase_amount IS NOT OLD.minimum_purchase_amount
                OR NEW.maximum_purchase_amount IS NOT OLD.maximum_purchase_amount
                OR NEW.calculation_method <> OLD.calculation_method
            )
            BEGIN SELECT RAISE(ABORT, 'approved cashback plan terms are immutable'); END;
        """)
    elif schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("""
            CREATE OR REPLACE FUNCTION compliance_cashbackplan_terms_frozen() RETURNS trigger AS $$
            BEGIN
                IF (OLD.status <> 'DRAFT' OR EXISTS (SELECT 1 FROM compliance_approvalrecord WHERE cashback_plan_id = OLD.id))
                AND (NEW.duration_months <> OLD.duration_months OR NEW.cooling_period_months <> OLD.cooling_period_months
                OR NEW.payout_months <> OLD.payout_months OR NEW.proposed_total_percentage <> OLD.proposed_total_percentage
                OR NEW.minimum_purchase_amount IS DISTINCT FROM OLD.minimum_purchase_amount
                OR NEW.maximum_purchase_amount IS DISTINCT FROM OLD.maximum_purchase_amount
                OR NEW.calculation_method <> OLD.calculation_method) THEN
                    RAISE EXCEPTION 'approved cashback plan terms are immutable';
                END IF;
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql;
        """)
        schema_editor.execute("DROP TRIGGER IF EXISTS compliance_cashbackplan_terms_frozen ON compliance_cashbackplan;")
        schema_editor.execute("""
            CREATE TRIGGER compliance_cashbackplan_terms_frozen BEFORE UPDATE ON compliance_cashbackplan
            FOR EACH ROW WHEN (OLD.status <> 'DRAFT' OR EXISTS (SELECT 1 FROM compliance_approvalrecord WHERE cashback_plan_id = OLD.id))
            EXECUTE FUNCTION compliance_cashbackplan_terms_frozen();
        """)


class Migration(migrations.Migration):
    dependencies = [("compliance", "0007_cashbackplan_calculation_method_and_more")]
    operations = [migrations.RunPython(reinstall_triggers, migrations.RunPython.noop)]
