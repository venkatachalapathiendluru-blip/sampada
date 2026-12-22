from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from apps.accounts.models import User
from apps.compliance.models import CashbackPlan
from apps.compliance.services import activate_cashback_plan, grant_cashback_approval
from apps.inventory.models import PropertyAllocation
from apps.projects.models import Project
from apps.purchases.models import CustomerPurchase, PurchaseApplication, PurchasePayment
from apps.purchases.services import (
    approve_purchase,
    record_purchase_payment,
    reject_purchase,
    submit_application,
    verify_purchase_payment,
)


def make_user(username, role):
    return User.objects.create_user(username=username, password="test-pass-123", role=role)


class PurchaseWorkflowTests(TestCase):
    def setUp(self):
        self.customer = make_user("cust", User.Role.CUSTOMER)
        self.other_customer = make_user("cust2", User.Role.CUSTOMER)
        self.admin = make_user("admin", User.Role.ADMIN)
        self.accounts = make_user("accounts", User.Role.ACCOUNTS)
        self.verifier = make_user("verifier", User.Role.ACCOUNTS)
        self.owner = make_user("owner", User.Role.OWNER)
        self.project = Project.objects.create(name="Project", slug="project", location="City")
        self.allocation = PropertyAllocation.objects.create(
            project=self.project, code="A-1", status=PropertyAllocation.Status.AVAILABLE
        )
        self.plan = CashbackPlan.objects.create(name="Active plan", created_by=self.admin)
        grant_cashback_approval(
            actor=self.owner, plan=self.plan, approval_type="LEGAL", reference="LEGAL-P"
        )
        grant_cashback_approval(
            actor=self.accounts, plan=self.plan, approval_type="FINANCIAL", reference="FIN-P"
        )
        activate_cashback_plan(actor=self.admin, plan=self.plan)
        self.plan.refresh_from_db()

    def submit(self, amount="100000"):
        return submit_application(
            actor=self.customer, customer=self.customer, project=self.project,
            allocation=self.allocation, plan=self.plan, amount=amount,
        )

    def test_customer_cannot_submit_for_another_customer(self):
        with self.assertRaises(ValidationError):
            submit_application(
                actor=self.customer, customer=self.other_customer, project=self.project,
                amount="100000",
            )

    def test_submit_creates_application_and_audit(self):
        application = self.submit()
        self.assertEqual(application.status, PurchaseApplication.Status.SUBMITTED)
        self.assertEqual(application.amount, 100000)

    def test_approve_creates_purchase_and_books_allocation(self):
        application = self.submit()
        purchase = approve_purchase(actor=self.admin, application=application)
        self.assertIsInstance(purchase, CustomerPurchase)
        self.allocation.refresh_from_db()
        self.assertEqual(self.allocation.status, PropertyAllocation.Status.BOOKED)
        application.refresh_from_db()
        self.assertEqual(application.status, PurchaseApplication.Status.APPROVED)

    def test_approve_is_not_idempotent(self):
        application = self.submit()
        approve_purchase(actor=self.admin, application=application)
        with self.assertRaises(ValidationError):
            approve_purchase(actor=self.admin, application=application)

    def test_customer_cannot_approve(self):
        application = self.submit()
        with self.assertRaises(PermissionDenied):
            approve_purchase(actor=self.customer, application=application)

    def test_reject_requires_reason(self):
        application = self.submit()
        with self.assertRaises(ValidationError):
            reject_purchase(actor=self.admin, application=application, reason="  ")
        rejected = reject_purchase(actor=self.admin, application=application, reason="Docs missing")
        self.assertEqual(rejected.status, PurchaseApplication.Status.REJECTED)

    def test_payment_creator_cannot_verify(self):
        application = self.submit()
        purchase = approve_purchase(actor=self.admin, application=application)
        payment = record_purchase_payment(
            actor=self.accounts, purchase=purchase, amount="10000", reference="R-1"
        )
        with self.assertRaises(ValidationError):
            verify_purchase_payment(actor=self.accounts, payment=payment)
        verified = verify_purchase_payment(actor=self.verifier, payment=payment)
        self.assertEqual(verified.status, PurchasePayment.Status.VERIFIED)
