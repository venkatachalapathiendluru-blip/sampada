"""SQLite rebuilds a table when adding columns, which silently drops the Phase 1
activation/immutability triggers on ``compliance_cashbackplan``. This migration
reinstalls the exact guard triggers so the Phase 1 financial controls remain intact.
"""

import importlib

from django.db import migrations


def _triggers():
    return importlib.import_module(
        "apps.compliance.migrations.0003_install_approval_triggers"
    )


def reinstall(apps, schema_editor):
    vendor = schema_editor.connection.vendor
    module = _triggers()
    if vendor == "sqlite":
        statements = module.SQLITE_FORWARD
    elif vendor == "postgresql":
        statements = module.POSTGRES_FORWARD
    else:
        return
    for statement in statements:
        schema_editor.execute(statement)


def remove(apps, schema_editor):
    vendor = schema_editor.connection.vendor
    module = _triggers()
    if vendor == "sqlite":
        statements = module.SQLITE_REVERSE
    elif vendor == "postgresql":
        statements = module.POSTGRES_REVERSE
    else:
        return
    for statement in statements:
        schema_editor.execute(statement)


class Migration(migrations.Migration):
    dependencies = [
        ("compliance", "0004_cashbackplan_description_cashbackplan_is_demo"),
    ]

    operations = [
        migrations.RunPython(reinstall, remove),
    ]
