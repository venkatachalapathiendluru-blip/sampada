from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.inventory.models import AllocationReservation, PropertyAllocation
from apps.inventory.services import reserve_allocation, transition_allocation
from apps.projects.models import Project


class InventoryWorkflowTests(TestCase):
    def setUp(self):
        self.actor = User.objects.create_user(username="staff", role="ADMIN")
        self.customer = User.objects.create_user(username="buyer", role="CUSTOMER")
        self.project = Project.objects.create(
            name="Reviewed project", slug="reviewed-project", location="Tirupati",
            publication_status="PUBLISHED", is_demo=False,
            relationship_type="COMPANY_OWNED",
        )
        self.allocation = PropertyAllocation.objects.create(
            project=self.project, code="P-01", dimensions="30 x 40",
            area_sqyd=Decimal("133.33"), area_sqft=Decimal("1200"),
            base_price=Decimal("1000000"), additional_charges=Decimal("50000"),
            total_customer_price=Decimal("1050000"),
        )

    def test_duplicate_plot_numbers_are_rejected(self):
        with self.assertRaises(IntegrityError):
            PropertyAllocation.objects.create(project=self.project, code="P-01")

    def test_invalid_transition_and_sold_protection(self):
        with self.assertRaises(ValidationError):
            transition_allocation(actor=self.actor, allocation=self.allocation, status="SOLD")
        transition_allocation(actor=self.actor, allocation=self.allocation, status="BLOCKED")
        transition_allocation(actor=self.actor, allocation=self.allocation, status="AVAILABLE")
        transition_allocation(actor=self.actor, allocation=self.allocation, status="RESERVED")
        transition_allocation(actor=self.actor, allocation=self.allocation, status="SOLD")
        with self.assertRaises(ValidationError):
            transition_allocation(actor=self.actor, allocation=self.allocation, status="AVAILABLE")

    def test_reservation_conflict_is_prevented(self):
        expiry = timezone.now() + timedelta(days=1)
        reserve_allocation(actor=self.actor, allocation=self.allocation, customer=self.customer, expires_at=expiry)
        with self.assertRaises(ValidationError):
            reserve_allocation(actor=self.actor, allocation=self.allocation, customer=self.customer, expires_at=expiry)
        self.assertEqual(AllocationReservation.objects.count(), 1)

    def test_price_validation_requires_total_to_match(self):
        self.allocation.total_customer_price = Decimal("1000000")
        with self.assertRaises(ValidationError):
            self.allocation.full_clean()
