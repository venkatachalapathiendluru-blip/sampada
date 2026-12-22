from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import CustomerProfile
from apps.compliance.models import CashbackPlan
from apps.partners.models import AgentProfile
from apps.projects.models import Project

User = get_user_model()

DEMO_PROJECTS = [
    ("kalkiri", "Kalkiri", "Cheekatipalle", "RESIDENTIAL_PLOT"),
    ("puttur-town", "Puttur Town", "Puttur, Andhra Pradesh", "RESIDENTIAL_LAYOUT"),
    ("advitha-layout", "Advitha Layout", "Tukivakam", "RESIDENTIAL_LAYOUT"),
    ("taduku", "Taduku", "Taduku", "RESIDENTIAL_PLOT"),
    ("haripriva-gardens", "Haripriva Gardens", "Confirm exact project location", "RESIDENTIAL_LAYOUT"),
    ("mukkoti", "Mukkoti", "Mukkoti", "LAND_PARCEL"),
    ("apalaya-gunta", "Apalaya Gunta", "Apalaya Gunta", "RESIDENTIAL_PLOT"),
    ("other-projects", "Other projects", "Details shared on enquiry", "OTHER"),
]

DEMO_DISCLAIMER = (
    "Demo project record. Plot sizes, survey numbers, prices, titles, approvals and "
    "availability are not verified or published. Confirm all facts through the admin "
    "dashboard before any publication."
)


class Command(BaseCommand):
    help = "Seed clearly-labelled demo projects, a draft cashback plan and optional demo accounts."

    def add_arguments(self, parser):
        parser.add_argument(
            "--with-accounts",
            action="store_true",
            help="Also create clearly-labelled demo accounts (development only).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        for order, (slug, name, location, property_type) in enumerate(DEMO_PROJECTS):
            Project.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "location": location,
                    "property_type": property_type,
                    "short_description": "Demo project record — verified details to be added by an administrator.",
                    "description": DEMO_DISCLAIMER,
                    "publication_status": Project.Publication.PUBLISHED,
                    "verified_title_status": "NOT_VERIFIED",
                    "documents_status": "NOT_VERIFIED",
                    "display_order": order,
                    "is_demo": True,
                },
            )
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(DEMO_PROJECTS)} demo projects."))

        plan, created = CashbackPlan.objects.get_or_create(
            name="Illustrative 24-month cashback plan (demo)",
            defaults={
                "description": (
                    "Illustrative configuration only. Not active or published until one "
                    "structured LEGAL and one structured FINANCIAL approval are recorded."
                ),
                "duration_months": 25,
                "cooling_period_months": 1,
                "payout_months": 24,
                "proposed_total_percentage": 100,
                "status": CashbackPlan.Status.DRAFT,
                "is_demo": True,
            },
        )
        self.stdout.write(
            self.style.SUCCESS(f"Demo cashback plan {'created' if created else 'already present'} (DRAFT).")
        )

        if options["with_accounts"]:
            self._seed_accounts()

    def _seed_accounts(self):
        demos = [
            ("demo_owner", User.Role.OWNER),
            ("demo_admin", User.Role.ADMIN),
            ("demo_accounts", User.Role.ACCOUNTS),
            ("demo_sales", User.Role.SALES),
            ("demo_agent", User.Role.AGENT),
            ("demo_customer", User.Role.CUSTOMER),
        ]
        for username, role in demos:
            user, created = User.objects.get_or_create(
                username=username, defaults={"role": role, "email": f"{username}@example.com"}
            )
            if created:
                user.set_password("DemoPass!2345")
                user.is_verified = True
                user.save()
            if role == User.Role.CUSTOMER:
                CustomerProfile.objects.get_or_create(user=user, defaults={"is_demo": True})
            if role == User.Role.AGENT:
                AgentProfile.objects.get_or_create(
                    user=user, defaults={"agent_code": "DEMO-AGENT-01", "verification_status": "PENDING"}
                )
        self.stdout.write(
            self.style.SUCCESS(
                "Created demo accounts (password DemoPass!2345). FOR DEVELOPMENT ONLY — never use in production."
            )
        )
