from django.db import migrations


def _sqlite_cashback_guard(operation):
    return f"""
    CREATE TRIGGER compliance_cashback_active_guard_{operation.lower()}
    BEFORE {operation} ON compliance_cashbackplan
    FOR EACH ROW WHEN NEW.status = 'ACTIVE'
    BEGIN
        SELECT CASE WHEN NOT EXISTS (
            SELECT 1 FROM compliance_approvalrecord a
            WHERE a.cashback_plan_id = NEW.id
              AND a.approval_type = 'LEGAL'
              AND (NEW.created_by_id IS NULL OR a.approver_id <> NEW.created_by_id)
        ) THEN RAISE(ABORT, 'cashback activation requires a valid legal approval') END;
        SELECT CASE WHEN NOT EXISTS (
            SELECT 1 FROM compliance_approvalrecord a
            WHERE a.cashback_plan_id = NEW.id
              AND a.approval_type = 'FINANCIAL'
              AND (NEW.created_by_id IS NULL OR a.approver_id <> NEW.created_by_id)
        ) THEN RAISE(ABORT, 'cashback activation requires a valid financial approval') END;
        SELECT CASE WHEN (
            SELECT COUNT(DISTINCT a.approver_id) FROM compliance_approvalrecord a
            WHERE a.cashback_plan_id = NEW.id AND a.approval_type IN ('LEGAL', 'FINANCIAL')
        ) < 2 THEN RAISE(ABORT, 'cashback activation requires two distinct approvers') END;
    END;
    """


def _sqlite_commission_guard(operation):
    return f"""
    CREATE TRIGGER partners_commission_active_guard_{operation.lower()}
    BEFORE {operation} ON partners_commissionpolicy
    FOR EACH ROW WHEN NEW.status = 'ACTIVE'
    BEGIN
        SELECT CASE WHEN NOT EXISTS (
            SELECT 1 FROM compliance_approvalrecord a
            WHERE a.commission_policy_id = NEW.id
              AND a.approval_type = 'LEGAL'
              AND (NEW.created_by_id IS NULL OR a.approver_id <> NEW.created_by_id)
        ) THEN RAISE(ABORT, 'commission activation requires a valid legal approval') END;
        SELECT CASE WHEN NOT EXISTS (
            SELECT 1 FROM compliance_approvalrecord a
            WHERE a.commission_policy_id = NEW.id
              AND a.approval_type = 'FINANCIAL'
              AND (NEW.created_by_id IS NULL OR a.approver_id <> NEW.created_by_id)
        ) THEN RAISE(ABORT, 'commission activation requires a valid financial approval') END;
        SELECT CASE WHEN (
            SELECT COUNT(DISTINCT a.approver_id) FROM compliance_approvalrecord a
            WHERE a.commission_policy_id = NEW.id AND a.approval_type IN ('LEGAL', 'FINANCIAL')
        ) < 2 THEN RAISE(ABORT, 'commission activation requires two distinct approvers') END;
    END;
    """


SQLITE_FORWARD = [
    "DROP TRIGGER IF EXISTS compliance_approvalrecord_no_update;",
    "DROP TRIGGER IF EXISTS compliance_approvalrecord_no_delete;",
    "DROP TRIGGER IF EXISTS compliance_cashback_active_guard_insert;",
    "DROP TRIGGER IF EXISTS compliance_cashback_active_guard_update;",
    "DROP TRIGGER IF EXISTS partners_commission_active_guard_insert;",
    "DROP TRIGGER IF EXISTS partners_commission_active_guard_update;",
    "CREATE TRIGGER compliance_approvalrecord_no_update BEFORE UPDATE ON compliance_approvalrecord "
    "BEGIN SELECT RAISE(ABORT, 'approval records are immutable'); END;",
    "CREATE TRIGGER compliance_approvalrecord_no_delete BEFORE DELETE ON compliance_approvalrecord "
    "BEGIN SELECT RAISE(ABORT, 'approval records are immutable'); END;",
    _sqlite_cashback_guard("INSERT"),
    _sqlite_cashback_guard("UPDATE"),
    _sqlite_commission_guard("INSERT"),
    _sqlite_commission_guard("UPDATE"),
]

SQLITE_REVERSE = [
    "DROP TRIGGER IF EXISTS compliance_approvalrecord_no_update;",
    "DROP TRIGGER IF EXISTS compliance_approvalrecord_no_delete;",
    "DROP TRIGGER IF EXISTS compliance_cashback_active_guard_insert;",
    "DROP TRIGGER IF EXISTS compliance_cashback_active_guard_update;",
    "DROP TRIGGER IF EXISTS partners_commission_active_guard_insert;",
    "DROP TRIGGER IF EXISTS partners_commission_active_guard_update;",
]

POSTGRES_FORWARD = [
    """
    CREATE OR REPLACE FUNCTION compliance_approvalrecord_immutable() RETURNS trigger AS $$
    BEGIN
        RAISE EXCEPTION 'approval records are immutable';
    END;
    $$ LANGUAGE plpgsql;
    """,
    """
    CREATE OR REPLACE FUNCTION compliance_cashback_active_guard() RETURNS trigger AS $$
    BEGIN
        IF NEW.status = 'ACTIVE' THEN
            IF NOT EXISTS (
                SELECT 1 FROM compliance_approvalrecord a
                WHERE a.cashback_plan_id = NEW.id AND a.approval_type = 'LEGAL'
                  AND (NEW.created_by_id IS NULL OR a.approver_id <> NEW.created_by_id)
            ) THEN
                RAISE EXCEPTION 'cashback activation requires a valid legal approval';
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM compliance_approvalrecord a
                WHERE a.cashback_plan_id = NEW.id AND a.approval_type = 'FINANCIAL'
                  AND (NEW.created_by_id IS NULL OR a.approver_id <> NEW.created_by_id)
            ) THEN
                RAISE EXCEPTION 'cashback activation requires a valid financial approval';
            END IF;
            IF (
                SELECT COUNT(DISTINCT a.approver_id) FROM compliance_approvalrecord a
                WHERE a.cashback_plan_id = NEW.id AND a.approval_type IN ('LEGAL', 'FINANCIAL')
            ) < 2 THEN
                RAISE EXCEPTION 'cashback activation requires two distinct approvers';
            END IF;
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """,
    """
    CREATE OR REPLACE FUNCTION partners_commission_active_guard() RETURNS trigger AS $$
    BEGIN
        IF NEW.status = 'ACTIVE' THEN
            IF NOT EXISTS (
                SELECT 1 FROM compliance_approvalrecord a
                WHERE a.commission_policy_id = NEW.id AND a.approval_type = 'LEGAL'
                  AND (NEW.created_by_id IS NULL OR a.approver_id <> NEW.created_by_id)
            ) THEN
                RAISE EXCEPTION 'commission activation requires a valid legal approval';
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM compliance_approvalrecord a
                WHERE a.commission_policy_id = NEW.id AND a.approval_type = 'FINANCIAL'
                  AND (NEW.created_by_id IS NULL OR a.approver_id <> NEW.created_by_id)
            ) THEN
                RAISE EXCEPTION 'commission activation requires a valid financial approval';
            END IF;
            IF (
                SELECT COUNT(DISTINCT a.approver_id) FROM compliance_approvalrecord a
                WHERE a.commission_policy_id = NEW.id AND a.approval_type IN ('LEGAL', 'FINANCIAL')
            ) < 2 THEN
                RAISE EXCEPTION 'commission activation requires two distinct approvers';
            END IF;
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """,
    "DROP TRIGGER IF EXISTS compliance_approvalrecord_no_update ON compliance_approvalrecord;",
    "DROP TRIGGER IF EXISTS compliance_approvalrecord_no_delete ON compliance_approvalrecord;",
    "DROP TRIGGER IF EXISTS compliance_cashback_active_guard ON compliance_cashbackplan;",
    "DROP TRIGGER IF EXISTS partners_commission_active_guard ON partners_commissionpolicy;",
    "CREATE TRIGGER compliance_approvalrecord_no_update BEFORE UPDATE ON compliance_approvalrecord "
    "FOR EACH ROW EXECUTE FUNCTION compliance_approvalrecord_immutable();",
    "CREATE TRIGGER compliance_approvalrecord_no_delete BEFORE DELETE ON compliance_approvalrecord "
    "FOR EACH ROW EXECUTE FUNCTION compliance_approvalrecord_immutable();",
    "CREATE TRIGGER compliance_cashback_active_guard BEFORE INSERT OR UPDATE ON compliance_cashbackplan "
    "FOR EACH ROW EXECUTE FUNCTION compliance_cashback_active_guard();",
    "CREATE TRIGGER partners_commission_active_guard BEFORE INSERT OR UPDATE ON partners_commissionpolicy "
    "FOR EACH ROW EXECUTE FUNCTION partners_commission_active_guard();",
]

POSTGRES_REVERSE = [
    "DROP TRIGGER IF EXISTS compliance_approvalrecord_no_update ON compliance_approvalrecord;",
    "DROP TRIGGER IF EXISTS compliance_approvalrecord_no_delete ON compliance_approvalrecord;",
    "DROP TRIGGER IF EXISTS compliance_cashback_active_guard ON compliance_cashbackplan;",
    "DROP TRIGGER IF EXISTS partners_commission_active_guard ON partners_commissionpolicy;",
    "DROP FUNCTION IF EXISTS compliance_approvalrecord_immutable();",
    "DROP FUNCTION IF EXISTS compliance_cashback_active_guard();",
    "DROP FUNCTION IF EXISTS partners_commission_active_guard();",
]


def install_approval_triggers(apps, schema_editor):
    vendor = schema_editor.connection.vendor
    if vendor == "sqlite":
        statements = SQLITE_FORWARD
    elif vendor == "postgresql":
        statements = POSTGRES_FORWARD
    else:
        return
    for statement in statements:
        schema_editor.execute(statement)


def remove_approval_triggers(apps, schema_editor):
    vendor = schema_editor.connection.vendor
    if vendor == "sqlite":
        statements = SQLITE_REVERSE
    elif vendor == "postgresql":
        statements = POSTGRES_REVERSE
    else:
        return
    for statement in statements:
        schema_editor.execute(statement)


class Migration(migrations.Migration):
    dependencies = [
        ("compliance", "0002_approvalrecord_and_more"),
        ("partners", "0002_remove_commissionpolicy_commission_active_requires_approvals_and_more"),
    ]
    operations = [
        migrations.RunPython(install_approval_triggers, remove_approval_triggers),
    ]
