from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError, connection
from django.test import TestCase
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.api.views import money
from apps.cashback.models import CashbackSchedule
from apps.compliance.models import CashbackPlan
from apps.compliance.services import (
    activate_cashback_plan,
    create_cashback_plan_version,
    grant_cashback_approval,
)
from apps.crm.models import Lead
from apps.inventory.models import PropertyAllocation
from apps.partners.admin import CommissionEntryAdmin
from apps.partners.models import AgentProfile, CommissionEntry
from apps.projects.models import Project
from apps.purchases.models import (
    CustomerPurchase,
    PurchaseDocument,
    PurchasePayment,
    PurchasePaymentReceipt,
)
from apps.reporting.models import ReconciliationRecord


def make_user(username, role="CUSTOMER"):
    return User.objects.create_user(username=username, password="StrongPass!2345", role=role)


def active_plan(*, creator, legal, financial, name="Active plan"):
    plan = CashbackPlan.objects.create(name=name, created_by=creator)
    grant_cashback_approval(actor=legal, plan=plan, approval_type="LEGAL", reference="LEGAL-T")
    grant_cashback_approval(
        actor=financial, plan=plan, approval_type="FINANCIAL", reference="FIN-T"
    )
    activate_cashback_plan(actor=creator, plan=plan)
    plan.refresh_from_db()
    return plan


class ApiTestCase(APITestCase):
    def auth(self, username):
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": username, "password": "StrongPass!2345"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")


class AgentLeadIsolationTests(ApiTestCase):
    def setUp(self):
        self.project = Project.objects.create(name="P", slug="p", location="City")
        self.agent_one = make_user("agent-one", "AGENT")
        self.agent_two = make_user("agent-two", "AGENT")
        self.sales = make_user("sales-one", "SALES")
        self.own_lead = Lead.objects.create(
            full_name="Own", phone="111", agent=self.agent_one, consent_to_contact=True
        )
        self.other_lead = Lead.objects.create(
            full_name="Other", phone="222", agent=self.agent_two, consent_to_contact=True
        )

    def test_agent_sees_only_own_leads_and_cannot_open_others(self):
        self.auth("agent-one")
        listing = self.client.get("/api/v1/agent/leads/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual([item["id"] for item in listing.data], [self.own_lead.pk])
        detail = self.client.get(f"/api/v1/agent/leads/{self.other_lead.pk}/")
        self.assertEqual(detail.status_code, 403)
        dashboard = self.client.get("/api/v1/agent/dashboard/")
        self.assertEqual(dashboard.data["lead_count"], 1)

    def test_agent_can_update_own_lead(self):
        self.auth("agent-one")
        response = self.client.patch(
            f"/api/v1/agent/leads/{self.own_lead.pk}/",
            {"status": "CONTACTED"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "CONTACTED")

    def test_sales_sees_the_queue(self):
        self.auth("sales-one")
        listing = self.client.get("/api/v1/agent/leads/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.data), 2)

    def test_agent_referrals_use_agent_code_and_are_scoped(self):
        AgentProfile.objects.create(user=self.agent_one, agent_code="AGENT-001")
        AgentProfile.objects.create(user=self.agent_two, agent_code="AGENT-002")

        self.auth("agent-one")
        created = self.client.post(
            "/api/v1/agent/referrals/",
            {"code": "UNTRUSTED-CODE", "notes": "Interested in a site visit"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data["code"], "AGENT-001")

        self.auth("agent-two")
        self.assertEqual(self.client.get("/api/v1/agent/referrals/").data, [])


class PlanImmutabilityTests(TestCase):
    def setUp(self):
        self.admin = make_user("admin", "ADMIN")
        self.owner = make_user("owner", "OWNER")
        self.accounts = make_user("accounts", "ACCOUNTS")
        self.plan = CashbackPlan.objects.create(name="Plan", created_by=self.admin)
        grant_cashback_approval(
            actor=self.owner, plan=self.plan, approval_type="LEGAL", reference="LEGAL-1"
        )

    def test_terms_freeze_once_an_approval_exists(self):
        self.plan.proposed_total_percentage = Decimal("150")
        with self.assertRaises(ValidationError):
            self.plan.save()
        with self.assertRaises(ValidationError):
            CashbackPlan.objects.filter(pk=self.plan.pk).update(proposed_total_percentage=150)

    def test_database_trigger_blocks_raw_term_updates(self):
        with self.assertRaises(DatabaseError):
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE compliance_cashbackplan SET proposed_total_percentage = 150 WHERE id = %s",
                    [self.plan.pk],
                )

    def test_active_plan_cannot_be_deleted_and_new_version_is_created(self):
        grant_cashback_approval(
            actor=self.accounts, plan=self.plan, approval_type="FINANCIAL", reference="FIN-1"
        )
        activate_cashback_plan(actor=self.admin, plan=self.plan)
        self.plan.refresh_from_db()
        with self.assertRaises(ValidationError):
            self.plan.delete()
        replacement = create_cashback_plan_version(
            actor=self.admin, plan=self.plan, proposed_total_percentage=Decimal("110")
        )
        self.assertEqual(replacement.version, 2)
        self.assertEqual(replacement.supersedes_id, self.plan.pk)
        self.assertEqual(replacement.family_id, self.plan.family_id)
        self.assertEqual(replacement.status, CashbackPlan.Status.DRAFT)
        self.assertEqual(replacement.proposed_total_percentage, Decimal("110.000"))


class PurchaseCashbackJourneyTests(ApiTestCase):
    def setUp(self):
        self.project = Project.objects.create(name="P", slug="p", location="City")
        self.customer = make_user("buyer")
        self.other_customer = make_user("other-buyer")
        self.admin = make_user("admin", "ADMIN")
        self.accounts = make_user("accounts", "ACCOUNTS")
        self.owner = make_user("owner", "OWNER")
        self.plan = active_plan(
            creator=self.admin, legal=self.owner, financial=self.accounts, name="Journey plan"
        )

    def test_application_to_schedule_journey(self):
        self.auth("buyer")
        created = self.client.post(
            "/api/v1/customer/purchases/",
            {"project": "p", "plan": self.plan.pk, "amount": "100000"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data["plan"], self.plan.pk)

        self.auth("admin")
        reviewed = self.client.post(
            f"/api/v1/admin/purchases/{created.data['public_id']}/review/", {}, format="json"
        )
        self.assertEqual(reviewed.status_code, 200)
        self.assertEqual(reviewed.data["status"], "UNDER_REVIEW")
        approved = self.client.post(
            f"/api/v1/admin/purchases/{created.data['public_id']}/approve/", {}, format="json"
        )
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.data["plan_version"], self.plan.version)
        purchase_id = approved.data["public_id"]

        self.auth("accounts")
        recorded = self.client.post(
            f"/api/v1/admin/purchases/{purchase_id}/record-payment/",
            {"amount": "100000", "reference": "RCV-1"},
            format="json",
        )
        self.assertEqual(recorded.status_code, 201)
        self.assertEqual(recorded.data["status"], "RECORDED")
        self.assertEqual(recorded.data["receipts"], [])

        self.auth("owner")
        verified = self.client.post(
            f"/api/v1/admin/payments/{recorded.data['public_id']}/verify/", {}, format="json"
        )
        self.assertEqual(verified.status_code, 200)
        self.assertEqual(verified.data["status"], "VERIFIED")

        self.auth("accounts")
        premature = self.client.post(
            f"/api/v1/admin/purchases/{purchase_id}/generate-schedule/", {}, format="json"
        )
        self.assertEqual(premature.status_code, 201)
        schedule_id = premature.data["public_id"]
        self.assertEqual(premature.data["plan_version"], self.plan.version)
        self.assertEqual(premature.data["plan_percentage"], "100.000")

        self.auth("admin")
        repeat = self.client.post(
            f"/api/v1/admin/purchases/{purchase_id}/generate-schedule/", {}, format="json"
        )
        self.assertEqual(repeat.status_code, 201)
        self.assertEqual(repeat.data["public_id"], schedule_id)

        self.auth("buyer")
        schedules = self.client.get("/api/v1/customer/cashback-schedules/")
        self.assertEqual(len(schedules.data), 1)
        self.assertEqual(schedules.data[0]["plan_version"], self.plan.version)

    def test_application_requires_plan(self):
        self.auth("buyer")
        response = self.client.post(
            "/api/v1/customer/purchases/",
            {"project": "p", "amount": "100000"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("plan", response.data)

    def test_schedule_requires_verified_payment_coverage(self):
        application = self.client.post(
            "/api/v1/auth/login/",
            {"username": "buyer", "password": "StrongPass!2345"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {application.data['token']}")
        created = self.client.post(
            "/api/v1/customer/purchases/",
            {"project": "p", "plan": self.plan.pk, "amount": "100000"},
            format="json",
        )
        self.auth("admin")
        approved = self.client.post(
            f"/api/v1/admin/purchases/{created.data['public_id']}/approve/", {}, format="json"
        )
        response = self.client.post(
            f"/api/v1/admin/purchases/{approved.data['public_id']}/generate-schedule/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Verified payments", response.data["detail"])

    def test_admin_cannot_verify_payments(self):
        payment = PurchasePayment.objects.create(
            purchase=CustomerPurchase.objects.create(
                application=self._approved_application(),
                customer=self.customer,
                project=self.project,
                plan=self.plan,
                purchase_amount="100000",
            ),
            amount="100000",
            submitted_by=self.accounts,
        )
        self.auth("admin")
        response = self.client.post(
            f"/api/v1/admin/payments/{payment.public_id}/verify/", {}, format="json"
        )
        self.assertEqual(response.status_code, 403)

    def _approved_application(self):
        from apps.purchases.models import PurchaseApplication

        return PurchaseApplication.objects.create(
            customer=self.customer,
            project=self.project,
            plan=self.plan,
            amount="100000",
            status=PurchaseApplication.Status.APPROVED,
        )


class OperationalAdminTests(ApiTestCase):
    def setUp(self):
        self.project = Project.objects.create(name="P", slug="p", location="City")
        self.customer = make_user("buyer")
        self.admin = make_user("admin", "ADMIN")
        self.owner = make_user("owner", "OWNER")
        self.accounts = make_user("accounts", "ACCOUNTS")
        self.documents = make_user("documents", "DOCUMENTS")
        self.plan = active_plan(
            creator=self.admin, legal=self.owner, financial=self.accounts, name="Ops plan"
        )
        application = self._approved_application()
        self.purchase = CustomerPurchase.objects.create(
            application=application,
            customer=self.customer,
            project=self.project,
            plan=self.plan,
            purchase_amount="100000",
        )

    def _approved_application(self):
        from apps.purchases.models import PurchaseApplication

        return PurchaseApplication.objects.create(
            customer=self.customer,
            project=self.project,
            plan=self.plan,
            amount="100000",
            status=PurchaseApplication.Status.APPROVED,
        )

    def test_plan_lifecycle_endpoints(self):
        self.auth("admin")
        created = self.client.post(
            "/api/v1/admin/cashback-plans/",
            {
                "name": "API plan",
                "payout_months": 24,
                "cooling_period_months": 1,
                "duration_months": 25,
                "proposed_total_percentage": "100",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        plan_id = created.data["id"]
        self.assertEqual(created.data["status"], "DRAFT")

        self.auth("owner")
        legal = self.client.post(
            f"/api/v1/admin/cashback-plans/{plan_id}/approvals/",
            {"approval_type": "LEGAL", "reference": "LEGAL-API"},
            format="json",
        )
        self.assertEqual(legal.status_code, 201)

        self.auth("accounts")
        financial = self.client.post(
            f"/api/v1/admin/cashback-plans/{plan_id}/approvals/",
            {"approval_type": "FINANCIAL", "reference": "FIN-API"},
            format="json",
        )
        self.assertEqual(financial.status_code, 201)

        self.auth("admin")
        activated = self.client.post(
            f"/api/v1/admin/cashback-plans/{plan_id}/activate/", {}, format="json"
        )
        self.assertEqual(activated.status_code, 200)
        self.assertEqual(activated.data["status"], "ACTIVE")
        versioned = self.client.post(
            f"/api/v1/admin/cashback-plans/{plan_id}/new-version/", {}, format="json"
        )
        self.assertEqual(versioned.status_code, 201)
        self.assertEqual(versioned.data["version"], 2)

    def test_reconciliation_and_document_review(self):
        record = ReconciliationRecord.objects.create(reference="REC-1", amount="1000")
        document = PurchaseDocument.objects.create(
            purchase=self.purchase, document_type="RECEIPT", title="Receipt"
        )
        self.auth("accounts")
        reconciled = self.client.post(
            f"/api/v1/admin/reconciliations/{record.pk}/reconcile/",
            {"status": "MATCHED", "notes": "Bank match"},
            format="json",
        )
        self.assertEqual(reconciled.status_code, 200)
        self.assertEqual(reconciled.data["status"], "MATCHED")

        self.auth("documents")
        verified = self.client.post(
            f"/api/v1/admin/documents/{document.pk}/verify/", {}, format="json"
        )
        self.assertEqual(verified.status_code, 200)
        self.assertTrue(verified.data["is_verified"])

    def test_customer_receipt_listing_and_ownership(self):
        payment = PurchasePayment.objects.create(
            purchase=self.purchase, amount="100000", submitted_by=self.accounts
        )
        receipt = PurchasePaymentReceipt.objects.create(
            payment=payment,
            reference="RCPT-1",
            file=SimpleUploadedFile("receipt.txt", b"receipt"),
            uploaded_by=self.admin,
        )
        self.auth("buyer")
        listing = self.client.get("/api/v1/customer/receipts/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.data), 1)
        download = self.client.get(f"/api/v1/customer/receipts/{receipt.pk}/download/")
        self.assertEqual(download.status_code, 200)

        self.auth("owner")
        denied = self.client.get(f"/api/v1/customer/receipts/{receipt.pk}/download/")
        self.assertEqual(denied.status_code, 403)

        self.auth("buyer")
        other = make_user("other")
        self.auth("other")
        hidden = self.client.get(f"/api/v1/customer/receipts/{receipt.pk}/download/")
        self.assertEqual(hidden.status_code, 404)


class MoneyFormattingTests(TestCase):
    def test_money_is_normalized_to_two_decimals(self):
        self.assertEqual(money("1000"), "1000.00")
        self.assertEqual(money(Decimal("10.005")), "10.01")
        self.assertEqual(money(None), "0.00")


class CommissionAdminTests(TestCase):
    def test_commission_amount_is_immutable_and_admin_is_read_only(self):
        user = make_user("agent", "AGENT")
        profile = AgentProfile.objects.create(user=user, agent_code="A-1")
        entry = CommissionEntry.objects.create(agent_profile=profile, amount="100")
        entry.amount = Decimal("200")
        with self.assertRaises(ValidationError):
            entry.save()

        model_admin = CommissionEntryAdmin(CommissionEntry, None)
        self.assertFalse(model_admin.has_add_permission(None))
        self.assertFalse(model_admin.has_change_permission(None))
        self.assertFalse(model_admin.has_delete_permission(None))
        self.assertEqual(
            model_admin.get_readonly_fields(None),
            [field.name for field in CommissionEntry._meta.fields],
        )
