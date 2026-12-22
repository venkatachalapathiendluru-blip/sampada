#!/usr/bin/env python3
import argparse
import json
import os
import secrets
import sys
import time
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile

from apps.accounts.models import CustomerProfile
from apps.cashback.calculator import compute_plan
from apps.compliance.models import CashbackPlan
from apps.compliance.services import activate_cashback_plan, grant_cashback_approval
from apps.partners.models import AgentProfile
from apps.projects.models import Project
from apps.purchases.models import PurchasePayment, PurchasePaymentReceipt
from apps.reporting.models import AccountStatement

User = get_user_model()
PASSWORD = "E2ePass!2345"


def indian_group(value: str) -> str:
    if len(value) <= 3:
        return value
    head, tail = value[:-3], value[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    groups.append(tail)
    return ",".join(groups)


def inr(value, decimals=0) -> str:
    quantum = Decimal("1") if decimals == 0 else Decimal("0.01")
    amount = Decimal(value).quantize(quantum, rounding=ROUND_HALF_UP)
    text = f"{amount:.{decimals}f}"
    integer, _, fraction = text.partition(".")
    grouped = indian_group(integer)
    return f"₹{grouped}" + (f".{fraction}" if fraction else "")


def make_user(username: str, role: str):
    user, _ = User.objects.get_or_create(username=username)
    user.role = role
    user.email = f"{username}@example.com"
    user.is_verified = True
    user.set_password(PASSWORD)
    user.save()
    return user


def setup(run_id: str) -> dict:
    suffix = run_id[-8:].lower()
    amount_int = 100000 + int(secrets.randbelow(90000))
    amount = Decimal(amount_int).quantize(Decimal("0.01"))
    computed = compute_plan(amount, start_date=date.today())

    owner = make_user(f"e2e_owner_{suffix}", User.Role.OWNER)
    admin = make_user(f"e2e_admin_{suffix}", User.Role.ADMIN)
    accounts = make_user(f"e2e_accounts_{suffix}", User.Role.ACCOUNTS)
    creator = make_user(f"e2e_creator_{suffix}", User.Role.ADMIN)
    customer = make_user(f"e2e_customer_{suffix}", User.Role.CUSTOMER)
    agent_a = make_user(f"e2e_agent_a_{suffix}", User.Role.AGENT)
    agent_b = make_user(f"e2e_agent_b_{suffix}", User.Role.AGENT)

    CustomerProfile.objects.get_or_create(user=customer, defaults={"is_demo": True})
    AgentProfile.objects.get_or_create(
        user=agent_a, defaults={"agent_code": f"E2E-A-{suffix}"[:32], "verification_status": "VERIFIED"}
    )
    AgentProfile.objects.get_or_create(
        user=agent_b, defaults={"agent_code": f"E2E-B-{suffix}"[:32], "verification_status": "VERIFIED"}
    )

    project, _ = Project.objects.update_or_create(
        slug=f"e2e-project-{suffix}",
        defaults={
            "name": f"E2E Project {suffix}",
            "location": f"E2E Location {suffix}",
            "description": "Isolated browser validation record.",
            "short_description": "Isolated browser validation record.",
            "property_type": Project.PropertyType.RESIDENTIAL_PLOT,
            "relationship_type": Project.RelationshipType.COMPANY_OWNED,
            "legal_owner_name": "EDR GROUPS PVT LTD (staging fixture)",
            "seller_name": "EDR GROUPS PVT LTD (staging fixture)",
            "publication_status": Project.Publication.PUBLISHED,
            "verified_title_status": "VERIFIED",
            "documents_status": "VERIFIED",
            "display_order": 0,
            # This isolated staging fixture must be visible to public endpoints;
            # the database itself is disposable and never contains real records.
            "is_demo": False,
        },
    )

    plan = CashbackPlan.objects.create(
        name=f"E2E Active Plan {suffix}",
        description="Isolated browser validation plan.",
        duration_months=25,
        cooling_period_months=1,
        payout_months=24,
        proposed_total_percentage=Decimal("100"),
        status=CashbackPlan.Status.DRAFT,
        created_by=creator,
        is_demo=True,
    )
    grant_cashback_approval(
        actor=admin,
        plan=plan,
        approval_type="LEGAL",
        reference=f"E2E-LEGAL-{suffix}",
    )
    grant_cashback_approval(
        actor=accounts,
        plan=plan,
        approval_type="FINANCIAL",
        reference=f"E2E-FIN-{suffix}",
    )
    plan = activate_cashback_plan(actor=owner, plan=plan)
    plan.publication_status = CashbackPlan.PublicationStatus.PUBLISHED
    plan.save(update_fields=["publication_status", "updated_at"])

    statement_ref = f"E2E-STMT-{suffix}"
    AccountStatement.objects.create(
        customer=customer,
        period_start=computed["start_date"],
        period_end=computed["final_payment_date"],
        status=AccountStatement.Status.ISSUED,
        summary={"statement_ref": statement_ref, "verified_payments": inr(amount, 2)},
    )

    return {
        "run_id": suffix,
        "password": PASSWORD,
        "amount_raw": f"{amount:.2f}",
        "amount_display": inr(amount),
        "monthly_display": inr(computed["monthly_amount"], 2),
        "final_display": inr(computed["final_instalment_amount"], 2),
        "total_display": inr(computed["total_cashback"], 2),
        "total_display_plain": inr(computed["total_cashback"], 0),
        "project_id": project.id,
        "project_slug": project.slug,
        "project_name": project.name,
        "plan_id": plan.pk,
        "plan_name": plan.name,
        "statement_ref": statement_ref,
        "owner": owner.username,
        "admin": admin.username,
        "accounts": accounts.username,
        "creator": creator.username,
        "customer_username": customer.username,
        "agent_a": agent_a.username,
        "agent_b": agent_b.username,
    }


def add_receipt(reference: str, run_id: str) -> dict:
    payment = PurchasePayment.objects.filter(reference=reference).order_by("-created_at").first()
    if payment is None:
        raise SystemExit(f"Payment not found for reference {reference}")
    receipt = PurchasePaymentReceipt.objects.filter(payment=payment, reference=reference).first()
    if receipt is None:
        receipt = PurchasePaymentReceipt(
            payment=payment,
            reference=reference,
            uploaded_by=payment.verified_by or payment.submitted_by,
            is_verified=True,
        )
    if not receipt.file:
        receipt.file.save(f"{reference}.txt", ContentFile(b"E2E receipt\n"), save=True)
    else:
        receipt.save(update_fields=["payment", "reference", "uploaded_by", "is_verified", "updated_at"])
    return {
        "receipt_id": receipt.pk,
        "reference": receipt.reference,
        "file": receipt.file.name,
        "run_id": run_id,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["setup", "add-receipt", "lead-count"])
    parser.add_argument("--reference", default="")
    parser.add_argument("--run-id", default="")
    args = parser.parse_args()

    if args.action == "setup":
        run_id = time.strftime("%Y%m%d%H%M%S") + secrets.token_hex(3)
        payload = setup(run_id)
    elif args.action == "add-receipt":
        payload = add_receipt(args.reference, args.run_id)
    else:
        payload = {"count": Lead.objects.count()}

    print(json.dumps(payload, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
