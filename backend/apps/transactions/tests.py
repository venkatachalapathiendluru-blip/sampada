import importlib
import threading

from django.contrib import admin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, connection, connections, transaction
from django.test import TestCase, TransactionTestCase

from apps.accounts.models import User
from apps.core.models import AuditEvent
from apps.inventory.models import Plot
from apps.projects.models import Project
from apps.transactions.admin import PaymentRecordAdmin
from apps.transactions.models import Booking, PaymentRecord
from apps.transactions.services import (
    approve_reversal,
    record_payment,
    reject_payment,
    request_reversal,
    verify_payment,
)


def make_user(username, role):
    return User.objects.create_user(username=username, password="test-pass-123", role=role)


class PaymentTestCase(TestCase):
    def setUp(self):
        self.customer = make_user("customer", User.Role.CUSTOMER)
        self.sales = make_user("sales", User.Role.SALES)
        self.creator = make_user("pay_creator", User.Role.SALES)
        self.accounts = make_user("accounts", User.Role.ACCOUNTS)
        self.accounts2 = make_user("accounts2", User.Role.ACCOUNTS)
        self.owner = make_user("owner", User.Role.OWNER)
        self.owner2 = make_user("owner2", User.Role.OWNER)
        self.project = Project.objects.create(name="Project", slug="project", location="City")
        self.plot = Plot.objects.create(project=self.project, plot_number="P-1")
        self.booking = Booking.objects.create(customer=self.customer, plot=self.plot, created_by=self.sales)

    def record(self, creator=None, amount="100.00", reference="RCPT-1"):
        return record_payment(
            actor=creator or self.creator,
            booking=self.booking,
            amount=amount,
            reference=reference,
        )

    def verified(self, creator=None, verifier=None):
        payment = self.record(creator=creator)
        return verify_payment(actor=verifier or self.accounts, payment=payment)


class RecordAndVerifyTests(PaymentTestCase):
    def test_record_creates_recorded_payment_and_audit(self):
        payment = self.record()
        self.assertEqual(payment.status, PaymentRecord.Status.RECORDED)
        self.assertEqual(payment.created_by_id, self.creator.pk)
        self.assertTrue(
            AuditEvent.objects.filter(
                action="PAYMENT_RECORDED", object_id=str(payment.pk), actor=self.creator
            ).exists()
        )

    def test_invalid_amounts_are_rejected(self):
        for amount in ["0", "-1", "not-a-number"]:
            with self.subTest(amount=amount):
                with self.assertRaises(ValidationError):
                    self.record(amount=amount)

    def test_creator_cannot_verify_own_payment(self):
        payment = self.record(creator=self.accounts)
        with self.assertRaises(ValidationError):
            verify_payment(actor=self.accounts, payment=payment)

    def test_unauthorized_role_cannot_verify(self):
        payment = self.record()
        with self.assertRaises(PermissionDenied):
            verify_payment(actor=self.sales, payment=payment)

    def test_independent_verifier_succeeds_and_is_audited(self):
        payment = self.record()
        verified = verify_payment(actor=self.accounts, payment=payment)
        self.assertEqual(verified.status, PaymentRecord.Status.VERIFIED)
        self.assertEqual(verified.verified_by_id, self.accounts.pk)
        self.assertIsNotNone(verified.verified_at)
        self.assertTrue(
            AuditEvent.objects.filter(
                action="PAYMENT_VERIFIED", object_id=str(payment.pk), actor=self.accounts
            ).exists()
        )

    def test_duplicate_verification_is_rejected(self):
        payment = self.verified()
        with self.assertRaises(ValidationError):
            verify_payment(actor=self.accounts2, payment=payment)

    def test_legacy_pending_verification_can_be_verified_through_service(self):
        payment = PaymentRecord.objects.create(
            booking=self.booking,
            amount="250.00",
            status=PaymentRecord.Status.PENDING_VERIFICATION,
            created_by=self.creator,
        )
        verified = verify_payment(actor=self.accounts, payment=payment)
        self.assertEqual(verified.status, PaymentRecord.Status.VERIFIED)

    def test_reject_requires_reason_and_is_audited(self):
        payment = self.record()
        with self.assertRaises(ValidationError):
            reject_payment(actor=self.accounts, payment=payment, reason="   ")
        rejected = reject_payment(actor=self.accounts, payment=payment, reason="Duplicate receipt")
        self.assertEqual(rejected.status, PaymentRecord.Status.REJECTED)
        self.assertTrue(
            AuditEvent.objects.filter(
                action="PAYMENT_REJECTED", object_id=str(payment.pk), reason="Duplicate receipt"
            ).exists()
        )


class PaymentImmutabilityTests(PaymentTestCase):
    def test_verified_amount_cannot_be_modified(self):
        payment = self.verified()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                payment.amount = "9999.00"
                payment.save()

    def test_verified_reference_cannot_be_bulk_updated(self):
        payment = self.verified()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                PaymentRecord.objects.filter(pk=payment.pk).update(reference="NEW-REF")

    def test_verified_payment_cannot_regress_to_recorded(self):
        payment = self.verified()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                PaymentRecord.objects.filter(pk=payment.pk).update(status=PaymentRecord.Status.RECORDED)

    def test_verified_payment_cannot_be_deleted(self):
        payment = self.verified()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                payment.delete()

    def test_direct_creation_as_verified_is_blocked(self):
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                PaymentRecord.objects.create(
                    booking=self.booking,
                    amount="10.00",
                    status=PaymentRecord.Status.VERIFIED,
                    created_by=self.creator,
                )

    def test_direct_creation_as_rejected_is_blocked(self):
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                PaymentRecord.objects.create(
                    booking=self.booking,
                    amount="10.00",
                    status=PaymentRecord.Status.REJECTED,
                    created_by=self.creator,
                )

    def test_direct_creation_as_reversed_without_parent_is_blocked(self):
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                PaymentRecord.objects.create(
                    booking=self.booking,
                    amount="-10.00",
                    status=PaymentRecord.Status.REVERSED,
                    created_by=self.creator,
                )

    def test_bulk_update_cannot_bypass_verification_workflow(self):
        payment = self.record()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                PaymentRecord.objects.filter(pk=payment.pk).update(status=PaymentRecord.Status.VERIFIED)

    def test_bulk_update_cannot_bypass_rejection_reason(self):
        payment = self.record()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                PaymentRecord.objects.filter(pk=payment.pk).update(status=PaymentRecord.Status.REJECTED)

    def test_bulk_update_cannot_bypass_reversal_request_workflow(self):
        payment = self.verified()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                PaymentRecord.objects.filter(pk=payment.pk).update(
                    status=PaymentRecord.Status.REVERSAL_REQUESTED
                )

    def test_bulk_update_cannot_reverse_without_approval(self):
        payment = self.verified()
        request_reversal(actor=self.accounts, payment=payment, reason="Refund")
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                PaymentRecord.objects.filter(pk=payment.pk).update(status=PaymentRecord.Status.REVERSED)


class ReversalWorkflowTests(PaymentTestCase):
    def test_full_reversal_creates_separate_record_and_preserves_original(self):
        payment = self.verified()
        original_amount = payment.amount
        request_reversal(actor=self.accounts2, payment=payment, reason="Customer refund")
        reversal = approve_reversal(actor=self.owner, payment=payment)

        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentRecord.Status.REVERSED)
        self.assertEqual(payment.amount, original_amount)
        self.assertEqual(reversal.status, PaymentRecord.Status.REVERSED)
        self.assertEqual(reversal.reversal_of_id, payment.pk)
        self.assertEqual(reversal.amount, -original_amount)
        self.assertEqual(reversal.reversal_approved_by_id, self.owner.pk)

        actions = set(
            AuditEvent.objects.filter(object_id__in=[str(payment.pk), str(reversal.pk)]).values_list(
                "action", flat=True
            )
        )
        self.assertTrue(
            {
                "PAYMENT_RECORDED",
                "PAYMENT_VERIFIED",
                "PAYMENT_REVERSAL_REQUESTED",
                "PAYMENT_REVERSAL_RECORD_CREATED",
                "PAYMENT_REVERSED",
            }.issubset(actions),
            msg=actions,
        )

    def test_reversal_requires_verified_payment(self):
        payment = self.record()
        with self.assertRaises(ValidationError):
            request_reversal(actor=self.accounts, payment=payment, reason="Nope")

    def test_reversal_request_requires_reason(self):
        payment = self.verified()
        with self.assertRaises(ValidationError):
            request_reversal(actor=self.accounts, payment=payment, reason="  ")

    def test_reversal_approval_requires_pending_request(self):
        payment = self.verified()
        with self.assertRaises(ValidationError):
            approve_reversal(actor=self.owner, payment=payment)

    def test_reversal_approver_must_be_independent_of_verifier(self):
        payment = self.verified(verifier=self.owner)
        request_reversal(actor=self.accounts, payment=payment, reason="Refund")
        with self.assertRaises(ValidationError):
            approve_reversal(actor=self.owner, payment=payment)

    def test_reversal_approver_must_be_independent_of_creator(self):
        payment = self.verified(creator=self.owner)
        request_reversal(actor=self.accounts, payment=payment, reason="Refund")
        with self.assertRaises(ValidationError):
            approve_reversal(actor=self.owner, payment=payment)

    def test_unauthorized_role_cannot_request_reversal(self):
        payment = self.verified()
        with self.assertRaises(PermissionDenied):
            request_reversal(actor=self.sales, payment=payment, reason="Refund")

    def test_only_owner_can_approve_reversal(self):
        payment = self.verified()
        request_reversal(actor=self.accounts, payment=payment, reason="Refund")
        with self.assertRaises(PermissionDenied):
            approve_reversal(actor=self.accounts2, payment=payment)


class PaymentAdminTests(PaymentTestCase):
    def test_admin_cannot_add_payments(self):
        model_admin = PaymentRecordAdmin(PaymentRecord, admin.site)
        self.assertFalse(model_admin.has_add_permission(None))

    def test_admin_readonly_fields_include_financial_fields(self):
        model_admin = PaymentRecordAdmin(PaymentRecord, admin.site)
        readonly = model_admin.get_readonly_fields(None)
        for field in ["amount", "status", "reference", "verified_by"]:
            self.assertIn(field, readonly)

    def test_admin_cannot_delete_verified_payment(self):
        payment = self.verified()
        model_admin = PaymentRecordAdmin(PaymentRecord, admin.site)
        with self.assertRaises(PermissionDenied):
            model_admin.delete_model(None, payment)

    def test_admin_cannot_bulk_delete_verified_payment(self):
        payment = self.verified()
        model_admin = PaymentRecordAdmin(PaymentRecord, admin.site)
        with self.assertRaises(PermissionDenied):
            model_admin.delete_queryset(None, PaymentRecord.objects.filter(pk=payment.pk))


GUARD_MIGRATIONS = (
    "apps.core.migrations.0003_install_audit_triggers",
    "apps.compliance.migrations.0003_install_approval_triggers",
    "apps.transactions.migrations.0003_install_payment_triggers",
    "apps.transactions.migrations.0004_harden_payment_status_triggers",
)

GUARD_TRIGGERS = (
    "core_auditevent_no_update",
    "core_auditevent_no_delete",
    "compliance_approvalrecord_no_update",
    "compliance_approvalrecord_no_delete",
    "compliance_cashback_active_guard_insert",
    "compliance_cashback_active_guard_update",
    "partners_commission_active_guard_insert",
    "partners_commission_active_guard_update",
    "transactions_payment_insert_guard",
    "transactions_payment_status_guard",
    "transactions_payment_financial_immutable",
    "transactions_payment_no_delete",
)


class GuardAwareTransactionTestCase(TransactionTestCase):
    """TransactionTestCase needs to DELETE all rows between tests, which clashes with
    the immutability/guard triggers. Drop the guards only around Django's flush and
    reinstall them before each test body and after teardown."""

    def _drop_guards(self):
        if connection.vendor != "sqlite":
            return
        with connection.cursor() as cursor:
            for name in GUARD_TRIGGERS:
                cursor.execute(f"DROP TRIGGER IF EXISTS {name}")

    def _install_guards(self):
        if connection.vendor != "sqlite":
            return
        with connection.cursor() as cursor:
            for module_name in GUARD_MIGRATIONS:
                module = importlib.import_module(module_name)
                for statement in module.SQLITE_FORWARD:
                    cursor.execute(statement)

    def _fixture_setup(self):
        self._drop_guards()
        try:
            super()._fixture_setup()
        finally:
            self._install_guards()

    def _fixture_teardown(self):
        self._drop_guards()
        try:
            super()._fixture_teardown()
        finally:
            self._install_guards()


class ConcurrentVerificationTests(GuardAwareTransactionTestCase):
    def setUp(self):
        self.customer = make_user("ccustomer", User.Role.CUSTOMER)
        self.sales = make_user("csales", User.Role.SALES)
        self.verifier_a = make_user("cverifier_a", User.Role.ACCOUNTS)
        self.verifier_b = make_user("cverifier_b", User.Role.ACCOUNTS)
        self.project = Project.objects.create(name="CProject", slug="cproject", location="City")
        self.plot = Plot.objects.create(project=self.project, plot_number="C-1")
        self.booking = Booking.objects.create(customer=self.customer, plot=self.plot, created_by=self.sales)

    def test_only_one_concurrent_verification_succeeds(self):
        payment = record_payment(actor=self.sales, booking=self.booking, amount="100.00")
        payment_id = payment.pk
        barrier = threading.Barrier(2)
        results = []

        def worker(username):
            try:
                barrier.wait(timeout=15)
                actor = User.objects.get(username=username)
                target = PaymentRecord.objects.get(pk=payment_id)
                verify_payment(actor=actor, payment=target)
                results.append("ok")
            except Exception as exc:  # noqa: BLE001 - accept any protected rejection
                results.append(type(exc).__name__)
            finally:
                connections.close_all()

        threads = [
            threading.Thread(target=worker, args=("cverifier_a",)),
            threading.Thread(target=worker, args=("cverifier_b",)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=60)
        self.assertEqual(results.count("ok"), 1, msg=results)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentRecord.Status.VERIFIED)
        self.assertEqual(
            AuditEvent.objects.filter(
                action="PAYMENT_VERIFIED", object_id=str(payment_id)
            ).count(),
            1,
        )
