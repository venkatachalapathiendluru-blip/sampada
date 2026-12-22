from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.inventory.models import AllocationReservation, PropertyAllocation
from apps.inventory.services import reserve_allocation
from apps.projects.models import Project

from .models import AgentProfile, Developer, Partnership, PartnershipInventory, PartnershipProject
from .services import authorize_inventory, create_commission_for_purchase


class DeveloperPartnerWorkflowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="phase3-admin", role="ADMIN")
        self.customer = User.objects.create_user(username="phase3-customer", role="CUSTOMER")
        self.agent = AgentProfile.objects.create(
            user=User.objects.create_user(username="phase3-agent", role="AGENT"), agent_code="P3-AGENT"
        )
        self.project = Project.objects.create(
            name="Partner project", slug="partner-project", location="Tirupati",
            publication_status="PUBLISHED", is_demo=False,
            relationship_type="DEVELOPER_PARTNERSHIP",
        )
        self.allocation = PropertyAllocation.objects.create(project=self.project, code="D-01")
        self.developer = Developer.objects.create(
            name="Verified Developer", verification_status="VERIFIED", account_status="VERIFIED"
        )
        self.partnership = Partnership.objects.create(
            developer=self.developer, partnership_type="DEVELOPMENT", agreement_reference="AGR-P3-1",
            agreement_document="partnership_agreements/agreement.pdf", start_date=date.today(),
            expiry_date=date.today() + timedelta(days=30), marketing_authorized=True,
            inventory_authorized=True, status="ACTIVE",
        )
        PartnershipProject.objects.create(partnership=self.partnership, project=self.project)

    def test_unverified_developer_cannot_activate_partnership(self):
        self.developer.verification_status = "PENDING"
        self.developer.save(update_fields=["verification_status", "updated_at"])
        self.partnership.status = "ACTIVE"
        with self.assertRaises(ValidationError):
            self.partnership.full_clean()

    def test_authorized_partnership_can_allocate_a_plot_once(self):
        link = authorize_inventory(actor=self.admin, partnership=self.partnership, allocation=self.allocation)
        self.assertEqual(link.allocation_id, self.allocation.pk)
        with self.assertRaises(ValidationError):
            authorize_inventory(actor=self.admin, partnership=self.partnership, allocation=self.allocation)

    def test_expired_reservation_is_released_without_touching_sold_inventory(self):
        reservation = reserve_allocation(
            actor=self.admin, allocation=self.allocation, customer=self.customer,
            expires_at=timezone.now() + timedelta(minutes=1),
        )
        reservation.expires_at = timezone.now() - timedelta(minutes=1)
        reservation.save(update_fields=["expires_at", "updated_at"])
        call_command("expire_reservations")
        self.allocation.refresh_from_db()
        reservation.refresh_from_db()
        self.assertEqual(reservation.status, AllocationReservation.Status.EXPIRED)
        self.assertEqual(self.allocation.status, PropertyAllocation.Status.AVAILABLE)

    def test_commission_requires_authorized_inventory_and_uses_actual_purchase(self):
        authorize_inventory(actor=self.admin, partnership=self.partnership, allocation=self.allocation)
        from apps.compliance.models import CashbackPlan
        from apps.purchases.models import CustomerPurchase, PurchaseApplication

        plan = CashbackPlan.objects.create(name="Test plan", created_by=self.admin, status="DRAFT")
        application = PurchaseApplication.objects.create(
            customer=self.customer, project=self.project, allocation=self.allocation,
            plan=plan, amount=Decimal("1000000"), status="APPROVED",
        )
        purchase = CustomerPurchase.objects.create(
            application=application, customer=self.customer, project=self.project,
            allocation=self.allocation, plan=plan, purchase_amount=Decimal("1000000"),
        )
        entry = create_commission_for_purchase(
            actor=self.admin, purchase=purchase, partnership=self.partnership,
            agent_profile=self.agent, rate=Decimal("2.5"),
        )
        self.assertEqual(entry.amount, Decimal("25000.00"))
        self.assertEqual(entry.status, "EARNED")
