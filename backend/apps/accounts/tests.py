from django.core.exceptions import PermissionDenied
from django.test import TestCase

from apps.accounts.models import User
from apps.accounts.permissions import is_authorized, require_permission


def make_user(username, role):
    return User.objects.create_user(username=username, password="test-pass-123", role=role)


class PermissionHelperTests(TestCase):
    def test_anonymous_is_denied(self):
        self.assertFalse(is_authorized(None, "payment.verify"))

    def test_unknown_role_fails_closed(self):
        user = make_user("unknown", "NOT_A_REAL_ROLE")
        self.assertFalse(is_authorized(user, "payment.verify"))
        self.assertFalse(is_authorized(user, "approval.legal"))

    def test_customer_role_denied_financial_permissions(self):
        user = make_user("customer", User.Role.CUSTOMER)
        for permission in [
            "payment.record",
            "payment.verify",
            "payment.reversal.approve",
            "approval.legal",
            "approval.financial",
            "plan.activate",
        ]:
            with self.subTest(permission=permission):
                self.assertFalse(is_authorized(user, permission))

    def test_accounts_may_verify_but_not_approve_legal(self):
        user = make_user("accounts", User.Role.ACCOUNTS)
        self.assertTrue(is_authorized(user, "payment.verify"))
        self.assertTrue(is_authorized(user, "approval.financial"))
        self.assertFalse(is_authorized(user, "approval.legal"))
        self.assertFalse(is_authorized(user, "payment.reversal.approve"))

    def test_owner_may_approve_and_reverse(self):
        user = make_user("owner", User.Role.OWNER)
        self.assertTrue(is_authorized(user, "approval.legal"))
        self.assertTrue(is_authorized(user, "approval.financial"))
        self.assertTrue(is_authorized(user, "payment.reversal.approve"))
        self.assertTrue(is_authorized(user, "plan.activate"))

    def test_sales_cannot_verify_payments(self):
        user = make_user("sales", User.Role.SALES)
        self.assertTrue(is_authorized(user, "payment.record"))
        self.assertFalse(is_authorized(user, "payment.verify"))

    def test_superuser_is_allowed(self):
        user = User.objects.create_superuser(username="root", password="test-pass-123", email="root@example.com")
        self.assertTrue(is_authorized(user, "payment.verify"))
        self.assertTrue(is_authorized(user, "approval.legal"))

    def test_require_permission_raises_for_unauthorized(self):
        user = make_user("customer2", User.Role.CUSTOMER)
        with self.assertRaises(PermissionDenied):
            require_permission(user, "payment.verify")

    def test_unknown_permission_fails_closed(self):
        user = make_user("owner2", User.Role.OWNER)
        self.assertFalse(is_authorized(user, "totally.unknown.permission"))
        with self.assertRaises(PermissionDenied):
            require_permission(user, "totally.unknown.permission")
