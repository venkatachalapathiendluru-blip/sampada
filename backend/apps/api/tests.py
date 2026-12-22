from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.compliance.models import CashbackPlan
from apps.compliance.services import activate_cashback_plan, grant_cashback_approval
from apps.projects.models import Project
from apps.inventory.models import PropertyAllocation
from apps.purchases.models import PurchaseApplication


def make_user(username, role="CUSTOMER"):
    return User.objects.create_user(username=username, password="StrongPass!2345", role=role)


def token_for(client, username, password="StrongPass!2345"):
    response = client.post("/api/v1/auth/login/", {"username": username, "password": password}, format="json")
    return response.data["token"]


class AuthTests(APITestCase):
    def test_register_login_and_me(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {"username": "newuser", "password": "StrongPass!2345", "email": "a@example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        token = response.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        me = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["role"], "CUSTOMER")

    def test_anonymous_cannot_access_customer_dashboard(self):
        response = self.client.get("/api/v1/customer/dashboard/")
        self.assertIn(response.status_code, (401, 403))


class PublicApiTests(APITestCase):
    def test_calculator_returns_24_instalments(self):
        response = self.client.post(
            "/api/v1/public/calculator/", {"purchase_amount": "100000"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["instalment_count"], 24)
        self.assertEqual(response.data["monthly_amount"], "4166.67")
        self.assertEqual(response.data["final_instalment_amount"], "4166.59")
        self.assertEqual(len(response.data["instalments"]), 24)
        self.assertIn("Illustrative", response.data["disclaimer"])

    def test_enquiry_requires_consent(self):
        denial = self.client.post(
            "/api/v1/public/enquiries/",
            {"full_name": "A", "phone": "99999", "consent_to_contact": False},
            format="json",
        )
        self.assertEqual(denial.status_code, 400)
        accepted = self.client.post(
            "/api/v1/public/enquiries/",
            {"full_name": "A", "phone": "99999", "consent_to_contact": True},
            format="json",
        )
        self.assertEqual(accepted.status_code, 201)

    def test_public_project_exposes_only_public_inventory_and_seller_details(self):
        project = Project.objects.create(
            name="Public project", slug="public-project", location="Tirupati",
            publication_status="PUBLISHED", is_demo=False,
            relationship_type="DEVELOPER_PARTNERSHIP", seller_name="Verified Seller",
        )
        PropertyAllocation.objects.create(
            project=project, code="A-01", is_public=True, total_customer_price="900000"
        )
        PropertyAllocation.objects.create(project=project, code="A-02", is_public=False)
        response = self.client.get("/api/v1/public/projects/public-project/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["seller_name"], "Verified Seller")
        self.assertEqual(len(response.data["allocations"]), 1)


class CustomerIsolationTests(APITestCase):
    def setUp(self):
        self.project = Project.objects.create(name="P", slug="p", location="City")
        make_user("alice")
        make_user("bob")
        creator = make_user("planadmin", role="ADMIN")
        legal = make_user("planlegal", role="OWNER")
        financial = make_user("planfinance", role="ACCOUNTS")
        self.plan = CashbackPlan.objects.create(name="Active plan", created_by=creator)
        grant_cashback_approval(
            actor=legal, plan=self.plan, approval_type="LEGAL", reference="LEGAL-A"
        )
        grant_cashback_approval(
            actor=financial, plan=self.plan, approval_type="FINANCIAL", reference="FIN-A"
        )
        activate_cashback_plan(actor=creator, plan=self.plan)
        self.plan.refresh_from_db()

    def _auth(self, username):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_for(self.client, username)}")

    def test_customer_only_sees_own_purchases(self):
        self._auth("alice")
        created = self.client.post(
            "/api/v1/customer/purchases/",
            {"project": "p", "plan": self.plan.pk, "amount": "100000"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        alice = self.client.get("/api/v1/customer/purchases/")
        self.assertEqual(len(alice.data["applications"]), 1)

        self._auth("bob")
        bob = self.client.get("/api/v1/customer/purchases/")
        self.assertEqual(len(bob.data["applications"]), 0)

    def test_customer_cannot_access_admin_dashboard(self):
        self._auth("alice")
        response = self.client.get("/api/v1/admin/dashboard/")
        self.assertEqual(response.status_code, 403)

    def test_admin_can_access_admin_dashboard(self):
        make_user("boss", role="ADMIN")
        self._auth("boss")
        response = self.client.get("/api/v1/admin/dashboard/")
        self.assertEqual(response.status_code, 200)

    def test_owner_required_for_owner_endpoints(self):
        make_user("boss", role="ADMIN")
        self._auth("boss")
        response = self.client.get("/api/v1/owner/dashboard/")
        self.assertEqual(response.status_code, 403)


class RoleRoutingTests(APITestCase):
    uuid = "00000000-0000-0000-0000-000000000000"

    def setUp(self):
        make_user("sales", role="SALES")
        make_user("accounts", role="ACCOUNTS")
        make_user("admin", role="ADMIN")

    def _auth(self, username):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_for(self.client, username)}")

    def test_sales_can_view_purchase_queue_but_not_approve(self):
        self._auth("sales")
        self.assertEqual(self.client.get("/api/v1/admin/purchases/").status_code, 200)
        response = self.client.post(
            f"/api/v1/admin/purchases/{self.uuid}/approve/", {}, format="json"
        )
        self.assertEqual(response.status_code, 403)

    def test_sales_can_review_purchase_application(self):
        customer = make_user("buyer")
        project = Project.objects.create(name="Test project", slug="test-project", location="City")
        application = PurchaseApplication.objects.create(
            customer=customer, project=project, amount="100000"
        )

        self._auth("sales")
        response = self.client.post(
            f"/api/v1/admin/purchases/{application.public_id}/review/", {}, format="json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "UNDER_REVIEW")

    def test_accounts_can_view_payment_queue_but_not_dashboard(self):
        self._auth("accounts")
        self.assertEqual(self.client.get("/api/v1/admin/payments/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/dashboard/").status_code, 403)

    def test_admin_cannot_record_disbursement(self):
        self._auth("admin")
        response = self.client.post(
            "/api/v1/admin/cashback/999999/record-disbursement/", {}, format="json"
        )
        self.assertEqual(response.status_code, 403)
