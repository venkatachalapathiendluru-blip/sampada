import json
import os
import subprocess
import sys

from django.conf import settings as django_settings
from django.contrib import admin
from django.core.exceptions import ImproperlyConfigured
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError, transaction
from django.test import TestCase

from config.env import build_config

from .admin import AuditEventAdmin
from .audit import record_audit_event
from .models import AuditEvent
from .validators import validate_upload
from apps.accounts.models import User

STRONG_SECRET = "Zm9vYmFyMTIzNDU2Nzg5MGFiY2RlZmdoaWprbG1ub3BxcnN0dXZ3eHl6QUJDREVG"


def production_env(**overrides):
    env = {
        "DJANGO_ENV": "production",
        "DJANGO_DEBUG": "False",
        "DJANGO_SECRET_KEY": STRONG_SECRET,
        "DJANGO_ALLOWED_HOSTS": "example.com",
        "FRONTEND_ORIGIN": "https://app.example.com",
    }
    env.update(overrides)
    return env


class ProductionConfigTests(TestCase):
    def assert_invalid(self, env):
        with self.assertRaises(ImproperlyConfigured):
            build_config(env)

    def test_production_without_debug_configuration_fails(self):
        env = production_env()
        env.pop("DJANGO_DEBUG")
        self.assert_invalid(env)

    def test_production_with_debug_true_fails(self):
        self.assert_invalid(production_env(DJANGO_DEBUG="True"))

    def test_production_without_secret_fails(self):
        self.assert_invalid(production_env(DJANGO_SECRET_KEY=""))

    def test_production_with_weak_secret_fails(self):
        self.assert_invalid(production_env(DJANGO_SECRET_KEY="short"))

    def test_production_without_allowed_hosts_fails(self):
        self.assert_invalid(production_env(DJANGO_ALLOWED_HOSTS=""))

    def test_production_with_wildcard_hosts_fails(self):
        self.assert_invalid(production_env(DJANGO_ALLOWED_HOSTS="*"))

    def test_production_without_frontend_origin_fails(self):
        self.assert_invalid(production_env(FRONTEND_ORIGIN=""))

    def test_valid_production_configuration(self):
        config = build_config(production_env())
        self.assertTrue(config["is_production"])
        self.assertFalse(config["debug"])
        self.assertEqual(config["allowed_hosts"], ["example.com"])
        self.assertEqual(config["csrf_trusted_origins"], ["https://app.example.com"])

    def test_csrf_trusted_origins_can_be_explicit(self):
        config = build_config(production_env(CSRF_TRUSTED_ORIGINS="https://a.example.com,https://b.example.com"))
        self.assertEqual(config["csrf_trusted_origins"], ["https://a.example.com", "https://b.example.com"])

    def test_development_defaults_are_straightforward(self):
        config = build_config({})
        self.assertFalse(config["is_production"])
        self.assertTrue(config["debug"])
        self.assertEqual(config["allowed_hosts"], ["localhost", "127.0.0.1"])

    def test_invalid_environment_name_fails(self):
        self.assert_invalid({"DJANGO_ENV": "staging"})


class SettingsStartupTests(TestCase):
    def _run_settings(self, env):
        full_env = dict(os.environ)
        for key in [
            "DJANGO_ENV",
            "DJANGO_DEBUG",
            "DJANGO_SECRET_KEY",
            "DJANGO_ALLOWED_HOSTS",
            "FRONTEND_ORIGIN",
            "CSRF_TRUSTED_ORIGINS",
        ]:
            full_env.pop(key, None)
        full_env.update(env)
        code = (
            "import os,django,json;"
            "os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings');"
            "django.setup();"
            "from django.conf import settings;"
            "print(json.dumps({"
            "'DEBUG':settings.DEBUG,"
            "'SSL':getattr(settings,'SECURE_SSL_REDIRECT',False),"
            "'SESSION':getattr(settings,'SESSION_COOKIE_SECURE',False),"
            "'CSRF':getattr(settings,'CSRF_COOKIE_SECURE',False),"
            "'HSTS':getattr(settings,'SECURE_HSTS_SECONDS',0)"
            "}))"
        )
        return subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(django_settings.BASE_DIR),
            env=full_env,
            capture_output=True,
            text=True,
            timeout=120,
        )

    def _parse(self, result):
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        return json.loads(result.stdout.strip().splitlines()[-1])

    def test_production_settings_enable_https_and_secure_cookies(self):
        result = self._run_settings(production_env())
        data = self._parse(result)
        self.assertFalse(data["DEBUG"])
        self.assertTrue(data["SSL"])
        self.assertTrue(data["SESSION"])
        self.assertTrue(data["CSRF"])
        self.assertEqual(data["HSTS"], 31536000)

    def test_development_settings_start_without_secrets(self):
        result = self._run_settings({"DJANGO_ENV": "development"})
        data = self._parse(result)
        self.assertTrue(data["DEBUG"])
        self.assertFalse(data["SSL"])

    def test_production_startup_fails_without_secret(self):
        env = production_env()
        env.pop("DJANGO_SECRET_KEY")
        result = self._run_settings(env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)


class AuditEventTests(TestCase):
    def setUp(self):
        self.actor = User.objects.create_user(username="auditor", password="test-pass-123", role=User.Role.ACCOUNTS)

    def test_record_audit_event_captures_actor_and_states(self):
        event = record_audit_event(
            actor=self.actor,
            action="PAYMENT_VERIFIED",
            object_type="PaymentRecord",
            object_id="42",
            previous_state={"status": "RECORDED"},
            new_state={"status": "VERIFIED"},
            reason="checked",
            reference="ref-1",
        )
        self.assertEqual(event.actor_id, self.actor.pk)
        self.assertEqual(event.actor_label, "auditor")
        self.assertEqual(event.previous_state, {"status": "RECORDED"})
        self.assertEqual(event.new_state, {"status": "VERIFIED"})

    def test_audit_event_requires_fields(self):
        from django.core.exceptions import ValidationError

        with self.assertRaises(ValidationError):
            record_audit_event(actor=self.actor, action="", object_type="X", object_id="1")
        with self.assertRaises(ValidationError):
            record_audit_event(actor=self.actor, action="A", object_type="", object_id="1")
        with self.assertRaises(ValidationError):
            record_audit_event(actor=self.actor, action="A", object_type="X", object_id="")

    def test_audit_events_cannot_be_updated(self):
        event = record_audit_event(actor=self.actor, action="A", object_type="X", object_id="1")
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                event.reason = "tampered"
                event.save()

    def test_audit_events_cannot_be_deleted(self):
        event = record_audit_event(actor=self.actor, action="A", object_type="X", object_id="1")
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                event.delete()

    def test_audit_admin_is_read_only(self):
        model_admin = AuditEventAdmin(AuditEvent, admin.site)
        self.assertFalse(model_admin.has_add_permission(None))
        self.assertFalse(model_admin.has_change_permission(None))
        self.assertFalse(model_admin.has_delete_permission(None))
        self.assertIn("action", model_admin.get_readonly_fields(None))


class UploadValidationTests(TestCase):
    def test_allowed_document_is_accepted(self):
        validate_upload(SimpleUploadedFile("title.pdf", b"%PDF-1.4"))

    def test_disallowed_extension_is_rejected(self):
        from django.core.exceptions import ValidationError

        with self.assertRaises(ValidationError):
            validate_upload(SimpleUploadedFile("payload.exe", b"not an image"))

    def test_oversized_upload_is_rejected(self):
        from django.core.exceptions import ValidationError

        with self.assertRaises(ValidationError):
            validate_upload(SimpleUploadedFile("large.pdf", b"x" * (10 * 1024 * 1024 + 1)))

    def test_content_must_match_extension(self):
        from django.core.exceptions import ValidationError

        with self.assertRaises(ValidationError):
            validate_upload(SimpleUploadedFile("not-really-a-pdf.pdf", b"<html>"))
