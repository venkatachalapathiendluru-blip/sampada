from django.db import migrations


SQLITE_FORWARD = [
    "DROP TRIGGER IF EXISTS transactions_payment_status_guard;",
    "DROP TRIGGER IF EXISTS transactions_payment_financial_immutable;",
    """
    CREATE TRIGGER transactions_payment_status_guard
    BEFORE UPDATE OF status ON transactions_paymentrecord
    FOR EACH ROW
    WHEN NOT (
        OLD.status = NEW.status
        OR (
            OLD.status IN ('RECORDED', 'PENDING_VERIFICATION')
            AND (
                (
                    NEW.status = 'VERIFIED'
                    AND NEW.verified_by_id IS NOT NULL
                    AND NEW.verified_at IS NOT NULL
                    AND NEW.verified_by_id <> NEW.created_by_id
                )
                OR (
                    NEW.status = 'REJECTED'
                    AND TRIM(COALESCE(NEW.reversal_reason, '')) <> ''
                )
            )
        )
        OR (
            OLD.status = 'VERIFIED'
            AND NEW.status = 'REVERSAL_REQUESTED'
            AND TRIM(COALESCE(NEW.reversal_reason, '')) <> ''
            AND NEW.reversal_requested_at IS NOT NULL
        )
        OR (
            OLD.status = 'REVERSAL_REQUESTED'
            AND NEW.status = 'REVERSED'
            AND NEW.reversed_at IS NOT NULL
            AND NEW.reversal_approved_by_id IS NOT NULL
        )
    )
    BEGIN SELECT RAISE(ABORT, 'invalid payment status transition or missing workflow metadata'); END;
    """,
    """
    CREATE TRIGGER transactions_payment_financial_immutable
    BEFORE UPDATE OF amount, currency, booking_id, reference, payment_mode, created_by_id,
        verified_by_id, verified_at, reversal_of_id
    ON transactions_paymentrecord
    FOR EACH ROW WHEN OLD.status IN ('VERIFIED', 'REVERSAL_REQUESTED', 'REVERSED')
    BEGIN SELECT RAISE(ABORT, 'verified payment financial fields are immutable'); END;
    """,
]

SQLITE_REVERSE = [
    "DROP TRIGGER IF EXISTS transactions_payment_status_guard;",
    "DROP TRIGGER IF EXISTS transactions_payment_financial_immutable;",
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
    BEFORE UPDATE OF amount, currency, booking_id, reference, payment_mode, created_by_id,
        verified_by_id, verified_at
    ON transactions_paymentrecord
    FOR EACH ROW WHEN OLD.status IN ('VERIFIED', 'REVERSAL_REQUESTED', 'REVERSED')
    BEGIN SELECT RAISE(ABORT, 'verified payment financial fields are immutable'); END;
    """,
]

POSTGRES_FORWARD = [
    """
    CREATE OR REPLACE FUNCTION transactions_payment_status_guard() RETURNS trigger AS $$
    BEGIN
        IF NOT (
            OLD.status = NEW.status
            OR (
                OLD.status IN ('RECORDED', 'PENDING_VERIFICATION')
                AND (
                    (
                        NEW.status = 'VERIFIED'
                        AND NEW.verified_by_id IS NOT NULL
                        AND NEW.verified_at IS NOT NULL
                        AND NEW.verified_by_id <> NEW.created_by_id
                    )
                    OR (
                        NEW.status = 'REJECTED'
                        AND length(trim(coalesce(NEW.reversal_reason, ''))) > 0
                    )
                )
            )
            OR (
                OLD.status = 'VERIFIED'
                AND NEW.status = 'REVERSAL_REQUESTED'
                AND length(trim(coalesce(NEW.reversal_reason, ''))) > 0
                AND NEW.reversal_requested_at IS NOT NULL
            )
            OR (
                OLD.status = 'REVERSAL_REQUESTED'
                AND NEW.status = 'REVERSED'
                AND NEW.reversed_at IS NOT NULL
                AND NEW.reversal_approved_by_id IS NOT NULL
            )
        ) THEN
            RAISE EXCEPTION 'invalid payment status transition or missing workflow metadata';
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
    "DROP TRIGGER IF EXISTS transactions_payment_status_guard ON transactions_paymentrecord;",
    "DROP TRIGGER IF EXISTS transactions_payment_financial_immutable ON transactions_paymentrecord;",
    "CREATE TRIGGER transactions_payment_status_guard BEFORE UPDATE OF status ON transactions_paymentrecord "
    "FOR EACH ROW EXECUTE FUNCTION transactions_payment_status_guard();",
    "CREATE TRIGGER transactions_payment_financial_immutable BEFORE UPDATE OF amount, currency, booking_id, reference, payment_mode, created_by_id, verified_by_id, verified_at, reversal_of_id ON transactions_paymentrecord "
    "FOR EACH ROW EXECUTE FUNCTION transactions_payment_financial_immutable();",
]

POSTGRES_REVERSE = [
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
    "DROP TRIGGER IF EXISTS transactions_payment_status_guard ON transactions_paymentrecord;",
    "DROP TRIGGER IF EXISTS transactions_payment_financial_immutable ON transactions_paymentrecord;",
    "CREATE TRIGGER transactions_payment_status_guard BEFORE UPDATE OF status ON transactions_paymentrecord "
    "FOR EACH ROW EXECUTE FUNCTION transactions_payment_status_guard();",
    "CREATE TRIGGER transactions_payment_financial_immutable BEFORE UPDATE OF amount, currency, booking_id, reference, payment_mode, created_by_id, verified_by_id, verified_at ON transactions_paymentrecord "
    "FOR EACH ROW EXECUTE FUNCTION transactions_payment_financial_immutable();",
]


def _apply(schema_editor, statements):
    vendor = schema_editor.connection.vendor
    if vendor == "sqlite":
        chosen = statements[0]
    elif vendor == "postgresql":
        chosen = statements[1]
    else:
        return
    for statement in chosen:
        schema_editor.execute(statement)


def harden_payment_triggers(apps, schema_editor):
    _apply(schema_editor, (SQLITE_FORWARD, POSTGRES_FORWARD))


def restore_payment_triggers(apps, schema_editor):
    _apply(schema_editor, (SQLITE_REVERSE, POSTGRES_REVERSE))


class Migration(migrations.Migration):
    dependencies = [
        ("transactions", "0003_install_payment_triggers"),
    ]
    operations = [
        migrations.RunPython(harden_payment_triggers, restore_payment_triggers),
    ]
