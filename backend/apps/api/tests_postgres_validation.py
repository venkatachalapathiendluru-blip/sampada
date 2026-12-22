import threading
import unittest
from datetime import date, datetime
from decimal import Decimal
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, connection, connections, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.cashback.models import CashbackInstalment, CashbackSchedule
from apps.cashback.services import (
    approve_instalment,
    generate_schedule,
    mark_due,
    record_disbursement,
    submit_for_approval,
)
from apps.compliance.models import ApprovalRecord, CashbackPlan
from apps.compliance.services import (
    activate_cashback_plan,
    grant_cashback_approval,
)
from apps.core.audit import record_audit_event
from apps.core.models import AuditEvent
from apps.inventory.models import PropertyAllocation
from apps.projects.models import Project
from apps.purchases.models import CustomerPurchase, PurchaseApplication, PurchasePayment
from apps.purchases.services import (
    approve_purchase,
    record_purchase_payment,
    request_purchase_payment_reversal,
    approve_purchase_payment_reversal,
    submit_application,
    verify_purchase_payment,
)

POSTGRES_ONLY = unittest.skipUnless(
    connection.vendor == "postgresql", "PostgreSQL staging validation only"
)

EXPECTED_TRIGGERS = {
    "core_auditevent_no_delete",
    "core_auditevent_no_update",
    "compliance_approvalrecord_no_delete",
    "compliance_approvalrecord_no_update",
    "compliance_cashback_active_guard",
    "compliance_cashbackplan_no_delete",
    "compliance_cashbackplan_terms_frozen",
    "partners_commission_active_guard",
    "transactions_payment_financial_immutable",
    "transactions_payment_insert_guard",
    "transactions_payment_no_delete",
    "transactions_payment_status_guard",
}


def make_user(username, role):
    return User.objects.create_user(username=username, password="test-pass-123", role=role)


def make_active_plan(*, creator, legal, financial, activator):
    plan = CashbackPlan.objects.create(name="Postgres plan", created_by=creator)
    grant_cashback_approval(
        actor=legal, plan=plan, approval_type="LEGAL", reference="PG-LEGAL"
    )
    grant_cashback_approval(
        actor=financial, plan=plan, approval_type="FINANCIAL", reference="PG-FIN"
    )
    activate_cashback_plan(actor=activator, plan=plan)
    plan.refresh_from_db()
    return plan


def make_purchase(*, customer, project, plan, amount="100000"):
    application = PurchaseApplication.objects.create(
        customer=customer,
        project=project,
        plan=plan,
        amount=amount,
        status=PurchaseApplication.Status.APPROVED,
    )
    return CustomerPurchase.objects.create(
        application=application,
        customer=customer,
        project=project,
        plan=plan,
        purchase_amount=amount,
        cooling_period_months=1,
        instalment_count=24,
        approved_at=timezone.make_aware(datetime(2026, 1, 1, 12, 0)),
    )


@POSTGRES_ONLY
class PostgresTriggerInstallationTests(TestCase):
    def test_expected_guard_triggers_are_installed(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT DISTINCT trigger_name FROM information_schema.triggers "
                "WHERE trigger_schema = 'public'"
            )
            installed = {row[0] for row in cursor.fetchall()}
        self.assertEqual(installed, EXPECTED_TRIGGERS)


@POSTGRES_ONLY
class PostgresApprovalAndImmutabilityTests(TestCase):
    def setUp(self):
        self.creator = make_user("pg_creator", User.Role.ADMIN)
        self.legal = make_user("pg_legal", User.Role.OWNER)
        self.financial = make_user("pg_financial", User.Role.ACCOUNTS)
        self.other = make_user("pg_other", User.Role.OWNER)
        self.plan = CashbackPlan.objects.create(name="Immutable plan", created_by=self.creator)

    def test_activation_requires_independent_legal_and_financial_approvals(self):
        with self.assertRaises(ValidationError):
            activate_cashback_plan(actor=self.creator, plan=self.plan)
        grant_cashback_approval(
            actor=self.legal, plan=self.plan, approval_type="LEGAL", reference="L-1"
        )
        with self.assertRaises(ValidationError):
            activate_cashback_plan(actor=self.creator, plan=self.plan)
        with self.assertRaises(ValidationError):
            grant_cashback_approval(
                actor=self.legal, plan=self.plan, approval_type="FINANCIAL", reference="F-1"
            )
        with self.assertRaises(PermissionDenied):
            grant_cashback_approval(
                actor=self.creator, plan=self.plan, approval_type="FINANCIAL", reference="F-2"
            )
        grant_cashback_approval(
            actor=self.financial, plan=self.plan, approval_type="FINANCIAL", reference="F-3"
        )
        activated = activate_cashback_plan(actor=self.other, plan=self.plan)
        self.assertEqual(activated.status, CashbackPlan.Status.ACTIVE)

    def test_orm_bulk_and_raw_term_updates_are_blocked(self):
        grant_cashback_approval(
            actor=self.legal, plan=self.plan, approval_type="LEGAL", reference="L-2"
        )
        self.plan.proposed_total_percentage = Decimal("150")
        with self.assertRaises(ValidationError):
            self.plan.save()
        with self.assertRaises(ValidationError):
            CashbackPlan.objects.filter(pk=self.plan.pk).update(
                proposed_total_percentage=Decimal("150")
            )
        with self.assertRaises(ValidationError):
            CashbackPlan.objects.bulk_update([self.plan], ["proposed_total_percentage"])
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(
                        "UPDATE compliance_cashbackplan SET proposed_total_percentage = 150 "
                        "WHERE id = %s",
                        [self.plan.pk],
                    )
        self.plan.refresh_from_db()
        self.assertEqual(self.plan.proposed_total_percentage, Decimal("100.000"))

    def test_approval_and_audit_records_are_append_only(self):
        grant_cashback_approval(
            actor=self.legal, plan=self.plan, approval_type="LEGAL", reference="L-3"
        )
        approval = ApprovalRecord.objects.get(cashback_plan=self.plan)
        event = record_audit_event(
            actor=self.legal,
            action="PG_IMMUTABILITY_PROBE",
            object_type="CashbackPlan",
            object_id=self.plan.pk,
        )
        for model, pk, table in (
            (ApprovalRecord, approval.pk, "compliance_approvalrecord"),
            (AuditEvent, event.pk, "core_auditevent"),
        ):
            with self.subTest(table=table):
                with self.assertRaises(DatabaseError):
                    with transaction.atomic():
                        with connection.cursor() as cursor:
                            cursor.execute(
                                f"UPDATE {table} SET updated_at = NOW() WHERE id = %s", [pk]
                            )
                with self.assertRaises(DatabaseError):
                    with transaction.atomic():
                        with connection.cursor() as cursor:
                            cursor.execute(f"DELETE FROM {table} WHERE id = %s", [pk])
        self.assertTrue(ApprovalRecord.objects.filter(pk=approval.pk).exists())
        self.assertTrue(AuditEvent.objects.filter(pk=event.pk).exists())


@POSTGRES_ONLY
class PostgresPaymentScheduleTests(TestCase):
    def setUp(self):
        self.customer = make_user("pg_customer", User.Role.CUSTOMER)
        self.creator = make_user("pg_plan_creator", User.Role.ADMIN)
        self.legal = make_user("pg_legal2", User.Role.OWNER)
        self.financial = make_user("pg_financial2", User.Role.ACCOUNTS)
        self.verifier = make_user("pg_verifier", User.Role.ACCOUNTS)
        self.owner = make_user("pg_owner", User.Role.OWNER)
        self.project = Project.objects.create(
            name="PG Project", slug="pg-project", location="City"
        )
        self.plan = make_active_plan(
            creator=self.creator,
            legal=self.legal,
            financial=self.financial,
            activator=self.creator,
        )
        self.purchase = make_purchase(
            customer=self.customer, project=self.project, plan=self.plan
        )

    def _verified_payment(self, amount="100000"):
        payment = record_purchase_payment(
            actor=self.financial, purchase=self.purchase, amount=amount, reference="PG-RCV"
        )
        return verify_purchase_payment(actor=self.verifier, payment=payment)

    def test_payment_verification_and_reversal_rules(self):
        payment = record_purchase_payment(
            actor=self.financial, purchase=self.purchase, amount="100000", reference="PG-RCV-2"
        )
        with self.assertRaises(ValidationError):
            verify_purchase_payment(actor=self.financial, payment=payment)
        with self.assertRaises(PermissionDenied):
            verify_purchase_payment(actor=make_user("pg_admin", User.Role.ADMIN), payment=payment)
        verified = verify_purchase_payment(actor=self.verifier, payment=payment)
        self.assertEqual(verified.status, PurchasePayment.Status.VERIFIED)
        with self.assertRaises(ValidationError):
            verify_purchase_payment(actor=self.owner, payment=verified)

        requested = request_purchase_payment_reversal(
            actor=self.financial, payment=verified, reason="PG reversal"
        )
        self.assertEqual(requested.status, PurchasePayment.Status.REVERSAL_REQUESTED)
        with self.assertRaises(PermissionDenied):
            approve_purchase_payment_reversal(actor=self.verifier, payment=requested)
        reversal = approve_purchase_payment_reversal(actor=self.owner, payment=requested)
        verified.refresh_from_db()
        self.assertEqual(verified.status, PurchasePayment.Status.REVERSED)
        self.assertEqual(verified.amount, Decimal("100000.00"))
        self.assertEqual(reversal.amount, Decimal("-100000.00"))
        self.assertEqual(reversal.status, PurchasePayment.Status.REVERSED)

    def test_schedule_exact_decimal_math_and_duplicate_prevention(self):
        self._verified_payment()
        schedule = generate_schedule(
            actor=self.creator, purchase=self.purchase, start_date=date(2026, 1, 1)
        )
        self.assertEqual(schedule.instalment_count, 24)
        self.assertEqual(schedule.total_amount, Decimal("100000.00"))
        self.assertEqual(schedule.monthly_amount, Decimal("4166.67"))
        self.assertEqual(schedule.final_instalment_amount, Decimal("4166.59"))
        amounts = list(schedule.instalments.order_by("number").values_list("amount", flat=True))
        self.assertEqual(len(amounts), 24)
        self.assertEqual(sum(amounts), Decimal("100000.00"))
        self.assertEqual(amounts[0], Decimal("4166.67"))
        self.assertEqual(amounts[-1], Decimal("4166.59"))
        first = schedule.instalments.order_by("number").first()
        final = schedule.instalments.order_by("number").last()
        self.assertEqual(first.due_date, date(2026, 2, 1))
        self.assertEqual(final.due_date, date(2028, 1, 1))

        duplicate = generate_schedule(actor=self.creator, purchase=self.purchase)
        self.assertEqual(duplicate.pk, schedule.pk)
        self.assertEqual(
            CashbackSchedule.objects.filter(purchase=self.purchase).count(), 1
        )
        self.assertEqual(CashbackInstalment.objects.filter(schedule=schedule).count(), 24)

    def test_failed_audit_write_rolls_back_purchase_approval(self):
        application = submit_application(
            actor=self.customer,
            customer=self.customer,
            project=self.project,
            plan=self.plan,
            amount="100000",
        )
        with patch(
            "apps.purchases.services.record_audit_event",
            side_effect=RuntimeError("forced audit failure"),
        ):
            with self.assertRaises(RuntimeError):
                approve_purchase(actor=self.creator, application=application)
        application.refresh_from_db()
        self.assertEqual(application.status, PurchaseApplication.Status.SUBMITTED)
        self.assertFalse(CustomerPurchase.objects.filter(application=application).exists())


@POSTGRES_ONLY
class PostgresConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.customer = make_user("pg_ccustomer", User.Role.CUSTOMER)
        self.creator = make_user("pg_cplan_creator", User.Role.ADMIN)
        self.legal = make_user("pg_clegal", User.Role.OWNER)
        self.financial = make_user("pg_cfinancial", User.Role.ACCOUNTS)
        self.verifier_a = make_user("pg_cverifier_a", User.Role.ACCOUNTS)
        self.verifier_b = make_user("pg_cverifier_b", User.Role.ACCOUNTS)
        self.project = Project.objects.create(
            name="PG Concurrent Project", slug="pg-concurrent", location="City"
        )
        self.plan = make_active_plan(
            creator=self.creator,
            legal=self.legal,
            financial=self.financial,
            activator=self.creator,
        )
        self.purchase = make_purchase(
            customer=self.customer, project=self.project, plan=self.plan
        )

    def _run_two_threads(self, first, second, worker):
        barrier = threading.Barrier(2)
        results = []

        def run(actor):
            try:
                barrier.wait(timeout=15)
                results.append(worker(actor))
            except Exception as exc:  # noqa: BLE001 - protected rejection is expected
                results.append(type(exc).__name__)
            finally:
                connections.close_all()

        threads = [
            threading.Thread(target=run, args=(first,)),
            threading.Thread(target=run, args=(second,)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=60)
        return results

    def test_only_one_concurrent_payment_verification_succeeds(self):
        payment = record_purchase_payment(
            actor=self.financial, purchase=self.purchase, amount="100000", reference="PG-CC-1"
        )
        payment_id = payment.pk

        def worker(actor):
            target = PurchasePayment.objects.get(pk=payment_id)
            verify_purchase_payment(actor=actor, payment=target)
            return "ok"

        results = self._run_two_threads(self.verifier_a, self.verifier_b, worker)
        self.assertEqual(results.count("ok"), 1, msg=results)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PurchasePayment.Status.VERIFIED)
        self.assertEqual(
            AuditEvent.objects.filter(
                action="PURCHASE_PAYMENT_VERIFIED", object_id=str(payment.public_id)
            ).count(),
            1,
        )

    def test_only_one_concurrent_cashback_disbursement_succeeds(self):
        payment = record_purchase_payment(
            actor=self.financial, purchase=self.purchase, amount="100000", reference="PG-CC-2"
        )
        verify_purchase_payment(actor=self.verifier_a, payment=payment)
        schedule = generate_schedule(
            actor=self.creator, purchase=self.purchase, start_date=date(2026, 1, 1)
        )
        instalment = schedule.instalments.order_by("number").first()
        mark_due(actor=self.creator, instalment=instalment)
        submit_for_approval(actor=self.creator, instalment=instalment)
        approve_instalment(actor=self.creator, instalment=instalment, reference="PG-APR")
        instalment_id = instalment.pk

        def worker(actor):
            target = CashbackInstalment.objects.get(pk=instalment_id)
            record_disbursement(actor=actor, instalment=target, reference=f"PG-PAY-{actor.pk}")
            return "ok"

        results = self._run_two_threads(self.financial, self.verifier_b, worker)
        self.assertEqual(results.count("ok"), 1, msg=results)
        instalment.refresh_from_db()
        self.assertEqual(instalment.status, CashbackInstalment.Status.PAID)
        self.assertEqual(
            AuditEvent.objects.filter(
                action="CASHBACK_INSTALMENT_PAID", object_id=str(instalment_id)
            ).count(),
            1,
        )
