from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import ensure_customer_profile
from apps.cashback.services import (
    approve_instalment,
    generate_schedule,
    mark_due,
    record_disbursement,
    submit_for_approval,
)
from apps.compliance.models import ApprovalRecord, CashbackPlan
from apps.compliance.services import activate_cashback_plan, grant_cashback_approval
from apps.core.notifications import (
    notify_application_submitted,
    notify_cashback_paid,
    notify_payment_verified,
    notify_purchase_approved,
)
from apps.inventory.models import Plot
from apps.projects.models import Project
from apps.purchases.models import CustomerPurchase, PurchaseApplication
from apps.purchases.services import (
    approve_purchase,
    record_purchase_payment,
    review_purchase,
    submit_application,
    verify_purchase_payment,
)
from apps.transactions.models import Booking, PaymentRecord
from apps.transactions.services import record_payment as record_tx_payment, verify_payment as verify_tx_payment

User = get_user_model()

PASSWORD = "DemoPass!2345"


class Command(BaseCommand):
    help = "Create demo users and end-to-end flow data (new/running/completed) with notifications."

    @transaction.atomic
    def handle(self, *args, **options):
        users = self._ensure_users()
        project = self._ensure_project()
        plot = self._ensure_plot(project)
        plan = self._ensure_active_plan(users)

        # Scenario A: NEW - just submitted application
        app_new = self._ensure_application(
            users, project, plan,
            key="new", amount=Decimal("500000.00"), status_target="SUBMITTED",
        )
        notify_application_submitted(app_new)

        # Scenario B: RUNNING - approved, payment recorded but pending verification (no schedule yet)
        app_running = self._ensure_application(
            users, project, plan,
            key="running", amount=Decimal("750000.00"), status_target="APPROVED",
            referral="DEMO-REF-RUN",
        )
        purchase_running = self._ensure_purchase(users, app_running, amount=Decimal("750000.00"))
        notify_purchase_approved(purchase_running)
        payment_running = self._ensure_payment(users, purchase_running, ref="DEMO-PAY-RUN-001", amount=Decimal("750000.00"), verify=False)
        schedule_running = getattr(purchase_running, "cashback_schedule", None)  # only after verified payment

        # Scenario C: COMPLETED/PAYOUTS - approved, payment verified, some instalments paid/due/pending
        app_done = self._ensure_application(
            users, project, plan,
            key="done", amount=Decimal("1000000.00"), status_target="APPROVED",
            referral="DEMO-REF-DONE",
        )
        purchase_done = self._ensure_purchase(users, app_done, amount=Decimal("1000000.00"))
        notify_purchase_approved(purchase_done)
        payment_done = self._ensure_payment(users, purchase_done, ref="DEMO-PAY-DONE-001", amount=Decimal("1000000.00"), verify=True)
        notify_payment_verified(payment_done)
        schedule_done = self._ensure_schedule(users, purchase_done)
        self._progress_instalments(users, schedule_done)
        # send payout mail for paid instalments
        for inst in schedule_done.instalments.filter(status="PAID"):
            notify_cashback_paid(inst)

        # Transaction records (legacy booking/paymentrecord) for "transactions" visibility
        booking, tx = self._ensure_transaction(users, plot)

        self.stdout.write(self.style.SUCCESS("Demo flow data ready."))
        self.stdout.write(f"  password (all demo users): {PASSWORD}")
        for k in ["owner","admin","accounts","sales","agent","customer"]:
            u = users[k]
            self.stdout.write(f"  {k}: {u.username} ({u.role}) {u.email}")
        self.stdout.write(f"  plan: {plan.name} v{plan.version} [{plan.status}]")
        self.stdout.write(f"  NEW application: {app_new.public_id} [{app_new.status}] {app_new.amount}")
        running_sched = schedule_running.public_id if schedule_running else "None (awaiting verified payment)"
        self.stdout.write(f"  RUNNING application: {app_running.public_id} [{app_running.status}] purchase={purchase_running.public_id} payment={payment_running.public_id}[{payment_running.status}] schedule={running_sched}")
        self.stdout.write(f"  COMPLETED application: {app_done.public_id} [{app_done.status}] purchase={purchase_done.public_id} payment={payment_done.public_id}[{payment_done.status}] schedule={schedule_done.public_id}")
        if schedule_running:
            self._print_schedule_summary("RUNNING", schedule_running)
        else:
            self.stdout.write("  RUNNING instalments: (no schedule - payment not verified)")
        self._print_schedule_summary("COMPLETED", schedule_done)
        self.stdout.write(f"  transaction booking: {booking.id} [{booking.status}] plot={plot.plot_number} tx={tx.id}[{tx.status}] amount={tx.amount} ref={tx.reference}")

    def _print_schedule_summary(self, label, schedule):
        counts = {}
        for s in schedule.instalments.values_list("status", flat=True):
            counts[s] = counts.get(s, 0) + 1
        summary = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        self.stdout.write(f"  {label} instalments: {summary}")

    def _ensure_users(self):
        specs = [
            ("demo_owner", User.Role.OWNER, "owner@edr.demo"),
            ("demo_admin", User.Role.ADMIN, "admin@edr.demo"),
            ("demo_accounts", User.Role.ACCOUNTS, "accounts@edr.demo"),
            ("demo_sales", User.Role.SALES, "sales@edr.demo"),
            ("demo_agent", User.Role.AGENT, "agent@edr.demo"),
            ("demo_customer", User.Role.CUSTOMER, "customer@edr.demo"),
            ("demo_customer2", User.Role.CUSTOMER, "customer2@edr.demo"),
        ]
        users = {}
        for username, role, email in specs:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"role": role, "email": email, "is_verified": True, "phone": "9000000000"},
            )
            changed = created
            if created:
                user.set_password(PASSWORD)
            for field, val in [("role", role), ("is_verified", True), ("email", email)]:
                if getattr(user, field) != val:
                    setattr(user, field, val)
                    changed = True
            if changed:
                user.save()
            key = role.lower() if username != "demo_customer2" else "customer2"
            # don't overwrite primary role key for customer2
            if key not in users:
                users[key] = user
            if username == "demo_customer2":
                users["customer2"] = user
        ensure_customer_profile(users["customer"])
        ensure_customer_profile(users["customer2"])
        return users

    def _ensure_project(self):
        project, _ = Project.objects.update_or_create(
            slug="kalkiri",
            defaults={
                "name": "Kalkiri",
                "location": "Cheekatipalle, Andhra Pradesh",
                "property_type": Project.PropertyType.RESIDENTIAL_PLOT,
                "short_description": "Demo verified project record for end-to-end flow testing.",
                "description": "Demo project record used for flow validation. Confirm all legal/property facts before publication.",
                "publication_status": Project.Publication.PUBLISHED,
                "verified_title_status": "NOT_VERIFIED",
                "documents_status": "NOT_VERIFIED",
                "display_order": 0,
                "is_demo": True,
            },
        )
        return project

    def _ensure_plot(self, project):
        plot, _ = Plot.objects.get_or_create(
            project=project,
            plot_number="A-101",
            defaults={
                "area_sqft": Decimal("1200"),
                "status": Plot.Status.AVAILABLE,
                "indicative_price": Decimal("1000000"),
                "is_public": False,
            },
        )
        return plot

    def _ensure_active_plan(self, users):
        plan = CashbackPlan.objects.filter(name="Demo Flow Cashback Plan", is_demo=True).order_by("-version").first()
        if plan and plan.status == CashbackPlan.Status.ACTIVE:
            return plan
        if not plan:
            plan = CashbackPlan.objects.create(
                name="Demo Flow Cashback Plan",
                description="Demo plan for end-to-end flow validation. Activated via structured approvals.",
                duration_months=25, cooling_period_months=1, payout_months=24,
                proposed_total_percentage=Decimal("100.000"),
                status=CashbackPlan.Status.DRAFT, created_by=users["admin"], is_demo=True,
            )
        if not ApprovalRecord.objects.filter(cashback_plan=plan, approval_type=ApprovalRecord.ApprovalType.LEGAL).exists():
            grant_cashback_approval(actor=users["owner"], plan=plan, approval_type=ApprovalRecord.ApprovalType.LEGAL,
                                    reference="DEMO-LEGAL-APPROVAL-001", notes="Demo legal approval for flow validation.")
        if not ApprovalRecord.objects.filter(cashback_plan=plan, approval_type=ApprovalRecord.ApprovalType.FINANCIAL).exists():
            grant_cashback_approval(actor=users["accounts"], plan=plan, approval_type=ApprovalRecord.ApprovalType.FINANCIAL,
                                    reference="DEMO-FIN-APPROVAL-001", notes="Demo financial approval for flow validation.")
        plan.refresh_from_db()
        if plan.status != CashbackPlan.Status.ACTIVE:
            plan = activate_cashback_plan(actor=users["admin"], plan=plan)
        return plan

    def _ensure_application(self, users, project, plan, *, key, amount, status_target, referral="DEMO-REF-001"):
        customer = users["customer"] if key != "new" else users["customer2"]
        note_tag = f"[demo-flow:{key}]"
        existing = PurchaseApplication.objects.filter(customer=customer, project=project, plan=plan, notes__contains=note_tag).order_by("-created_at").first()
        if existing:
            return existing
        application = submit_application(
            actor=customer, customer=customer, project=project, amount=amount,
            allocation=None, plan=plan, source=PurchaseApplication.Source.WEB,
            agent=users["agent"], referral_code=referral,
            notes=f"{note_tag} Demo purchase application ({key}).",
        )
        if status_target == "SUBMITTED":
            return application
        # move to review/approved as needed
        if application.status == PurchaseApplication.Status.SUBMITTED:
            review_purchase(actor=users["sales"], application=application)
        application.refresh_from_db()
        if status_target == "UNDER_REVIEW":
            return application
        # APPROVED handled by _ensure_purchase
        return application

    def _ensure_purchase(self, users, application, amount):
        application.refresh_from_db()
        if hasattr(application, "purchase"):
            return application.purchase
        if application.status == PurchaseApplication.Status.SUBMITTED:
            review_purchase(actor=users["sales"], application=application)
            application.refresh_from_db()
        return approve_purchase(actor=users["admin"], application=application, approved_amount=amount)

    def _ensure_payment(self, users, purchase, *, ref, amount, verify):
        payment = purchase.payments.filter(reference=ref).order_by("-created_at").first()
        if not payment:
            payment = record_purchase_payment(
                actor=users["sales"], purchase=purchase, amount=amount,
                reference=ref, payment_mode="BANK_TRANSFER", currency="INR",
            )
        if verify and payment.status != "VERIFIED":
            payment = verify_purchase_payment(actor=users["accounts"], payment=payment)
        return payment

    def _ensure_schedule(self, users, purchase):
        schedule = getattr(purchase, "cashback_schedule", None)
        if schedule:
            return schedule
        return generate_schedule(actor=users["admin"], purchase=purchase, start_date=timezone.localdate())

    def _progress_instalments(self, users, schedule):
        """Make a mix: #1 PAID, #2 APPROVED (payout pending), #3 PENDING_APPROVAL, #4 DUE, rest SCHEDULED."""
        insts = list(schedule.instalments.order_by("number"))
        if not insts:
            return
        # #1 paid
        i1 = insts[0]
        self._move_to_paid(users, i1, ref="DEMO-CASHBACK-PAYOUT-001")
        # #2 approved (not yet disbursed)
        if len(insts) > 1:
            i2 = insts[1]
            self._move_to_approved(users, i2, ref="DEMO-CASHBACK-APPROVAL-002")
        # #3 pending approval
        if len(insts) > 2:
            i3 = insts[2]
            self._move_to_pending(users, i3)
        # #4 due
        if len(insts) > 3:
            i4 = insts[3]
            if i4.status == "SCHEDULED":
                mark_due(actor=users["accounts"], instalment=i4)

    def _move_to_pending(self, users, inst):
        inst.refresh_from_db()
        if inst.status == "SCHEDULED":
            mark_due(actor=users["accounts"], instalment=inst); inst.refresh_from_db()
        if inst.status == "DUE":
            submit_for_approval(actor=users["accounts"], instalment=inst); inst.refresh_from_db()
        return inst

    def _move_to_approved(self, users, inst, ref):
        self._move_to_pending(users, inst)
        inst.refresh_from_db()
        if inst.status == "PENDING_APPROVAL":
            approve_instalment(actor=users["admin"], instalment=inst, reference=ref); inst.refresh_from_db()
        return inst

    def _move_to_paid(self, users, inst, ref):
        approval_ref = ref.replace("PAYOUT", "APPROVAL")
        self._move_to_approved(users, inst, ref=approval_ref)
        inst.refresh_from_db()
        if inst.status == "APPROVED":
            record_disbursement(actor=users["accounts"], instalment=inst, reference=ref, mode="BANK_TRANSFER")
            inst.refresh_from_db()
        return inst

    def _ensure_transaction(self, users, plot):
        booking, _ = Booking.objects.get_or_create(
            customer=users["customer"], plot=plot, created_by=users["sales"],
            defaults={"status": Booking.Status.APPROVED, "notes": "[demo-flow] Demo booking transaction."},
        )
        tx = PaymentRecord.objects.filter(booking=booking, reference="DEMO-TXN-001").first()
        if not tx:
            tx = record_tx_payment(actor=users["sales"], booking=booking, amount=Decimal("100000.00"), currency="INR", payment_mode="BANK_TRANSFER", reference="DEMO-TXN-001")
            tx = verify_tx_payment(actor=users["accounts"], payment=tx)
        # pending/recorded one
        tx2 = PaymentRecord.objects.filter(booking=booking, reference="DEMO-TXN-002").first()
        if not tx2:
            record_tx_payment(actor=users["sales"], booking=booking, amount=Decimal("50000.00"), currency="INR", payment_mode="UPI", reference="DEMO-TXN-002")
        return booking, tx
