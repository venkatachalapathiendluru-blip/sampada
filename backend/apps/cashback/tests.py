from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from apps.accounts.models import User
from apps.cashback.calculator import compute_plan
from apps.cashback.models import CashbackFundingAllocation, CashbackInstalment, CashbackSchedule
from apps.cashback.services import (
    approve_instalment,
    generate_schedule,
    record_disbursement,
    submit_for_approval,
    mark_due,
    record_funding,
)
from apps.compliance.models import CashbackPlan
from apps.compliance.services import (
    activate_cashback_plan,
    grant_cashback_approval,
)
from apps.inventory.models import PropertyAllocation
from apps.projects.models import Project
from apps.purchases.models import CustomerPurchase, PurchaseApplication, PurchasePayment
from apps.purchases.services import record_purchase_payment, verify_purchase_payment


def make_user(username, role):
    return User.objects.create_user(username=username, password="test-pass-123", role=role)


class CalculatorTests(SimpleTestCase):
    def test_plan_has_24_instalments_and_exact_total(self):
        plan = compute_plan("100000", start_date=date(2026, 1, 1))
        self.assertEqual(plan["instalment_count"], 24)
        self.assertEqual(plan["cooling_period_months"], 1)
        self.assertEqual(plan["monthly_amount"], Decimal("4166.67"))
        self.assertEqual(plan["final_instalment_amount"], Decimal("4166.59"))
        self.assertEqual(sum(item["amount"] for item in plan["instalments"]), Decimal("100000.00"))

    def test_first_payment_falls_after_cooling_period(self):
        plan = compute_plan("100000", start_date=date(2026, 1, 1))
        self.assertEqual(plan["first_payment_date"], date(2026, 2, 1))
        self.assertEqual(plan["final_payment_date"], date(2028, 1, 1))

    def test_money_never_uses_binary_float(self):
        plan = compute_plan("500000")
        for item in plan["instalments"]:
            self.assertIsInstance(item["amount"], Decimal)

    def test_invalid_amount_is_rejected(self):
        for amount in ["0", "-5", "abc"]:
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    compute_plan(amount)


class CashbackScheduleTests(TestCase):
    def setUp(self):
        self.creator = make_user("plan_creator", User.Role.ADMIN)
        self.legal = make_user("legal_owner", User.Role.OWNER)
        self.financial = make_user("fin_accounts", User.Role.ACCOUNTS)
        self.activator = make_user("activator", User.Role.ADMIN)
        self.owner = make_user("owner", User.Role.OWNER)
        self.customer = make_user("buyer", User.Role.CUSTOMER)
        self.project = Project.objects.create(name="Project", slug="project", location="City")
        self.allocation = PropertyAllocation.objects.create(
            project=self.project, code="A-1", allocation_value="100000"
        )
        self.plan = CashbackPlan.objects.create(
            name="Illustrative 24 month plan", created_by=self.creator
        )
        grant_cashback_approval(
            actor=self.legal, plan=self.plan,
            approval_type="LEGAL", reference="LEGAL-1",
        )
        grant_cashback_approval(
            actor=self.financial, plan=self.plan,
            approval_type="FINANCIAL", reference="FIN-1",
        )
        activate_cashback_plan(actor=self.activator, plan=self.plan)
        self.plan.refresh_from_db()
        application = PurchaseApplication.objects.create(
            customer=self.customer, project=self.project, allocation=self.allocation,
            plan=self.plan, amount="100000", status=PurchaseApplication.Status.APPROVED,
        )
        self.purchase = CustomerPurchase.objects.create(
            application=application, customer=self.customer, project=self.project,
            allocation=self.allocation, plan=self.plan, purchase_amount="100000",
            cooling_period_months=1, instalment_count=24,
        )
        payment = record_purchase_payment(
            actor=self.financial, purchase=self.purchase, amount="100000", reference="RCV-1"
        )
        verify_purchase_payment(actor=self.owner, payment=payment)

    def test_generates_exactly_24_instalments_once(self):
        schedule = generate_schedule(actor=self.activator, purchase=self.purchase)
        self.assertEqual(schedule.instalments.count(), 24)
        self.assertEqual(
            sum(i.amount for i in schedule.instalments.all()),
            Decimal("100000.00"),
        )
        self.assertEqual(schedule.plan_version, 1)
        self.assertEqual(schedule.plan_percentage, Decimal("100.000"))
        repeat = generate_schedule(actor=self.activator, purchase=self.purchase)
        self.assertEqual(repeat.pk, schedule.pk)
        self.assertEqual(CashbackSchedule.objects.filter(purchase=self.purchase).count(), 1)

    def test_generation_requires_verified_payment_coverage(self):
        PurchasePayment.objects.create(
            purchase=self.purchase,
            amount="50000",
            status=PurchasePayment.Status.VERIFIED,
            submitted_by=self.financial,
            verified_by=self.owner,
        )
        fresh_purchase = CustomerPurchase.objects.create(
            application=PurchaseApplication.objects.create(
                customer=self.customer, project=self.project, plan=self.plan,
                amount="100000", status=PurchaseApplication.Status.APPROVED,
            ),
            customer=self.customer, project=self.project, plan=self.plan,
            purchase_amount="100000", cooling_period_months=1, instalment_count=24,
        )
        with self.assertRaises(ValidationError):
            generate_schedule(actor=self.activator, purchase=fresh_purchase)

    def test_generation_requires_active_plan(self):
        self.plan.status = CashbackPlan.Status.DRAFT
        self.plan.save(update_fields=["status"])
        with self.assertRaises(ValidationError):
            generate_schedule(actor=self.activator, purchase=self.purchase)

    def test_approval_and_disbursement_are_separate(self):
        schedule = generate_schedule(actor=self.activator, purchase=self.purchase)
        instalment = schedule.instalments.order_by("number").first()
        with self.assertRaises(ValidationError):
            record_disbursement(actor=self.financial, instalment=instalment, reference="PAY-1")
        mark_due(actor=self.activator, instalment=instalment)
        submit_for_approval(actor=self.activator, instalment=instalment)
        approve_instalment(actor=self.activator, instalment=instalment, reference="APR-1")
        instalment.refresh_from_db()
        self.assertEqual(instalment.status, CashbackInstalment.Status.APPROVED)
        self.assertIsNone(instalment.paid_at)
        record_disbursement(actor=self.financial, instalment=instalment, reference="PAY-1")
        instalment.refresh_from_db()
        self.assertEqual(instalment.status, CashbackInstalment.Status.PAID)
        self.assertIsNotNone(instalment.paid_at)

    def test_disbursement_requires_independent_actor(self):
        schedule = generate_schedule(actor=self.activator, purchase=self.purchase)
        instalment = schedule.instalments.order_by("number").first()
        mark_due(actor=self.activator, instalment=instalment)
        submit_for_approval(actor=self.activator, instalment=instalment)
        approve_instalment(actor=self.owner, instalment=instalment, reference="APR-1")
        with self.assertRaises(ValidationError):
            record_disbursement(actor=self.owner, instalment=instalment, reference="PAY-1")

    def test_public_applicability_requires_publication_and_scope(self):
        self.assertFalse(self.plan.is_publicly_applicable(project=self.project, allocation=self.allocation, amount=100000))
        self.plan.publication_status = CashbackPlan.PublicationStatus.PUBLISHED
        self.plan.save(update_fields=["publication_status"])
        self.plan.eligible_plots.add(self.allocation)
        self.assertTrue(self.plan.is_publicly_applicable(project=self.project, allocation=self.allocation, amount=100000))

    def test_funding_is_evidenced_and_limits_new_schedule(self):
        funding = record_funding(
            actor=self.activator,
            plan=self.plan,
            legal_entity="EDR Properties",
            funding_source="Approved reserve",
            approved_amount=Decimal("100000"),
            actual_funded_amount=Decimal("100000"),
            evidence_reference="FUND-001",
        )
        self.assertEqual(funding.remaining_balance, Decimal("100000"))
        schedule = generate_schedule(actor=self.activator, purchase=self.purchase)
        funding.refresh_from_db()
        self.assertEqual(funding.allocated_amount, schedule.total_amount)
        self.assertEqual(CashbackFundingAllocation.objects.count(), 1)
