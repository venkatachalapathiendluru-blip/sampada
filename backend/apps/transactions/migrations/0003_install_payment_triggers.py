from django.db import migrations


SQLITE_FORWARD = [
    "DROP TRIGGER IF EXISTS transactions_payment_insert_guard;",
    "DROP TRIGGER IF EXISTS transactions_payment_status_guard;",
    "DROP TRIGGER IF EXISTS transactions_payment_financial_immutable;",
    "DROP TRIGGER IF EXISTS transactions_payment_no_delete;",
    """
    CREATE TRIGGER transactions_payment_insert_guard
    BEFORE INSERT ON transactions_paymentrecord
    FOR EACH ROW
    WHEN NEW.status IN ('VERIFIED', 'REVERSAL_REQUESTED', 'REJECTED')
      OR (NEW.status = 'REVERSED' AND NEW.reversal_of_id IS NULL)
    BEGIN SELECT RAISE(ABORT, 'payments must be created as RECORDED; use the reversal workflow'); END;
    """,
    """
    CREATE TRIGGER transactions_payment_status_guard
    BEFORE UPDATE OF status ON transactions_paymentrecord
    FOR EACH ROW
    WHEN NOT (
        OLD.status = NEW.status
        OR (OLD.status IN ('RECORDED', 'PENDING_VERIFICATION') AND NEW.status IN ('VERIFIED', 'REJECTED'))
        OR (OLD.status = 'VERIFIED' AND NEW.status = 'REVERSAL_REQUESTED')
        OR (OLD.status = 'REVERSAL_REQUESTED' AND NEW.status = 'REVERSED')
    )
    BEGIN SELECT RAISE(ABORT, 'invalid payment status transition'); END;
    """,
    """
    CREATE TRIGGER transactions_payment_financial_immutable
    BEFORE UPDATE OF amount, currency, booking_id, reference, payment_mode, created_by_id, verified_by_id, verified_at
    ON transactions_paymentrecord
    FOR EACH ROW WHEN OLD.status IN ('VERIFIED', 'REVERSAL_REQUESTED', 'REVERSED')
    BEGIN SELECT RAISE(ABORT, 'verified payment financial fields are immutable'); END;
    """,
    """
    CREATE TRIGGER transactions_payment_no_delete
    BEFORE DELETE ON transactions_paymentrecord
    FOR EACH ROW WHEN OLD.status IN ('VERIFIED', 'REVERSAL_REQUESTED', 'REVERSED')
    BEGIN SELECT RAISE(ABORT, 'verified payment records cannot be deleted'); END;
    """,
]

SQLITE_REVERSE = [
    "DROP TRIGGER IF EXISTS transactions_payment_insert_guard;",
    "DROP TRIGGER IF EXISTS transactions_payment_status_guard;",
    "DROP TRIGGER IF EXISTS transactions_payment_financial_immutable;",
    "DROP TRIGGER IF EXISTS transactions_payment_no_delete;",
]

POSTGRES_FORWARD = [
    """
    CREATE OR REPLACE FUNCTION transactions_payment_insert_guard() RETURNS trigger AS $$
    BEGIN
        IF NEW.status IN ('VERIFIED', 'REVERSAL_REQUESTED', 'REJECTED')
           OR (NEW.status = 'REVERSED' AND NEW.reversal_of_id IS NULL) THEN
            RAISE EXCEPTION 'payments must be created as RECORDED; use the reversal workflow';
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """,
    """
    CREATE OR REPLACE FUNCTION transactions_payment_status_guard() RETURNS trigger AS $$
    BEGIN
        IF NOT (
            OLD.status = NEW.status
            OR (OLD.status IN ('RECORDED', 'PENDING_VERIFICATION') AND NEW.status IN ('VERIFIED', 'REJECTED'))
            OR (OLD.status = 'VERIFIED' AND NEW.status = 'REVERSAL_REQUESTED')
            OR (OLD.status = 'REVERSAL_REQUESTED' AND NEW.status = 'REVERSED')
        ) THEN
            RAISE EXCEPTION 'invalid payment status transition';
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """,
    """
    CREATE OR REPLACE FUNCTION transactions_payment_financial_immutable() RETURNS trigger AS $$
    BEGIN
        IF OLD.status IN ('VERIFIED', 'REVERSAL_REQUESTED', 'REVERSED') THEN
            RAISE EXCEPTION 'verified payment financial fields are immutable';
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """,
    """
    CREATE OR REPLACE FUNCTION transactions_payment_no_delete() RETURNS trigger AS $$
    BEGIN
        IF OLD.status IN ('VERIFIED', 'REVERSAL_REQUESTED', 'REVERSED') THEN
            RAISE EXCEPTION 'verified payment records cannot be deleted';
        END IF;
        RETURN OLD;
    END;
    $$ LANGUAGE plpgsql;
    """,
    "DROP TRIGGER IF EXISTS transactions_payment_insert_guard ON transactions_paymentrecord;",
    "DROP TRIGGER IF EXISTS transactions_payment_status_guard ON transactions_paymentrecord;",
    "DROP TRIGGER IF EXISTS transactions_payment_financial_immutable ON transactions_paymentrecord;",
    "DROP TRIGGER IF EXISTS transactions_payment_no_delete ON transactions_paymentrecord;",
    "CREATE TRIGGER transactions_payment_insert_guard BEFORE INSERT ON transactions_paymentrecord "
    "FOR EACH ROW EXECUTE FUNCTION transactions_payment_insert_guard();",
    "CREATE TRIGGER transactions_payment_status_guard BEFORE UPDATE OF status ON transactions_paymentrecord "
    "FOR EACH ROW EXECUTE FUNCTION transactions_payment_status_guard();",
    "CREATE TRIGGER transactions_payment_financial_immutable BEFORE UPDATE OF amount, currency, booking_id, reference, payment_mode, created_by_id, verified_by_id, verified_at ON transactions_paymentrecord "
    "FOR EACH ROW EXECUTE FUNCTION transactions_payment_financial_immutable();",
    "CREATE TRIGGER transactions_payment_no_delete BEFORE DELETE ON transactions_paymentrecord "
    "FOR EACH ROW EXECUTE FUNCTION transactions_payment_no_delete();",
]

POSTGRES_REVERSE = [
    "DROP TRIGGER IF EXISTS transactions_payment_insert_guard ON transactions_paymentrecord;",
    "DROP TRIGGER IF EXISTS transactions_payment_status_guard ON transactions_paymentrecord;",
    "DROP TRIGGER IF EXISTS transactions_payment_financial_immutable ON transactions_paymentrecord;",
    "DROP TRIGGER IF EXISTS transactions_payment_no_delete ON transactions_paymentrecord;",
    "DROP FUNCTION IF EXISTS transactions_payment_insert_guard();",
    "DROP FUNCTION IF EXISTS transactions_payment_status_guard();",
    "DROP FUNCTION IF EXISTS transactions_payment_financial_immutable();",
    "DROP FUNCTION IF EXISTS transactions_payment_no_delete();",
]


def install_payment_triggers(apps, schema_editor):
    vendor = schema_editor.connection.vendor
    if vendor == "sqlite":
        statements = SQLITE_FORWARD
    elif vendor == "postgresql":
        statements = POSTGRES_FORWARD
    else:
        return
    for statement in statements:
        schema_editor.execute(statement)


def remove_payment_triggers(apps, schema_editor):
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
        ("transactions", "0002_paymentrecord_reversal_approved_by_and_more"),
    ]
    operations = [
        migrations.RunPython(install_payment_triggers, remove_payment_triggers),
    ]
