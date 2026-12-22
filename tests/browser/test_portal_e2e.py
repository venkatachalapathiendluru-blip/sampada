#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SEED = Path(__file__).with_name("seed_e2e.py")
SEED_PYTHON = os.environ.get("E2E_DJANGO_PYTHON", str(ROOT / "backend" / ".venv" / "bin" / "python"))
FRONTEND_URL = os.environ.get("E2E_FRONTEND_URL", "http://127.0.0.1:3010").rstrip("/")
WAIT = 15000


def run_seed(*args):
    result = subprocess.run(
        [SEED_PYTHON, str(SEED), *args],
        check=True,
        capture_output=True,
        text=True,
        env=os.environ,
    )
    lines = [line for line in result.stdout.strip().splitlines() if line.strip()]
    return json.loads(lines[-1])


class PortalBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = run_seed("setup")
        cls.pw = sync_playwright().start()
        launch_options = {"headless": True}
        executable = os.environ.get("E2E_CHROMIUM_EXECUTABLE")
        if executable:
            launch_options["executable_path"] = executable
        cls.browser = cls.pw.chromium.launch(**launch_options)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def open_page(self):
        context = self.browser.new_context(accept_downloads=True, viewport={"width": 1440, "height": 1000})
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(WAIT)
        return page

    def login(self, page, username):
        page.goto(f"{FRONTEND_URL}/login")
        page.get_by_label("Username").fill(username)
        page.get_by_label("Password").fill(self.data["password"])
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_url(re.compile(r"/(customer|admin|agent|owner)(/|$)"))

    def goto(self, page, path):
        response = page.goto(f"{FRONTEND_URL}{path}")
        self.assertIsNotNone(response)
        self.assertLess(response.status, 400)

    def test_01_customer_login(self):
        page = self.open_page()
        self.login(page, self.data["customer_username"])
        expect(page.get_by_role("heading", name=re.compile("Welcome,"))).to_be_visible()
        expect(page.get_by_text(self.data["customer_username"]).first).to_be_visible()

    def test_02_customer_submits_purchase_application(self):
        page = self.open_page()
        self.login(page, self.data["customer_username"])
        self.goto(page, "/customer/purchases")
        expect(page.get_by_role("heading", name="New purchase application")).to_be_visible()

        project = page.get_by_label("Project")
        expect(project.locator(f'option[value="{self.data["project_slug"]}"]')).to_have_count(1)
        project.select_option(self.data["project_slug"])
        page.get_by_label("Amount (₹)").fill(self.data["amount_raw"])
        plan = page.get_by_label("Cashback plan")
        expect(plan.locator("option").filter(has_text=self.data["plan_name"])).to_have_count(1)
        plan.select_option(str(self.data["plan_id"]))
        page.get_by_role("button", name="Submit application").click()

        expect(page.get_by_text("Application submitted.")).to_be_visible()
        expect(page.get_by_role("row").filter(has_text=self.data["amount_display"]).first).to_be_visible()
        expect(page.get_by_role("row").filter(has_text=self.data["project_name"]).first).to_be_visible()

    def test_03_admin_reviews_and_approves_purchase(self):
        page = self.open_page()
        self.login(page, self.data["admin"])
        self.goto(page, "/admin/purchases")
        row = page.get_by_role("row").filter(has_text=self.data["customer_username"]).first
        expect(row).to_be_visible()
        row.get_by_role("button", name="Review").click()
        expect(page.get_by_text("Application moved to review.")).to_be_visible()

        row = page.get_by_role("row").filter(has_text=self.data["customer_username"]).first
        row.get_by_role("button", name="Approve").click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_label("Approved amount (₹)").fill(self.data["amount_raw"])
        dialog.get_by_role("button", name="Confirm approval").click()
        expect(page.get_by_text("Application approved.")).to_be_visible()
        expect(page.get_by_role("row").filter(has_text=self.data["customer_username"]).first).to_contain_text("APPROVED")

    def test_04_admin_records_and_accounts_verifies_payment(self):
        reference = f"E2E-PAY-{self.data['run_id']}"
        page = self.open_page()
        self.login(page, self.data["admin"])
        self.goto(page, "/admin/payments")
        select = page.locator("select").first
        option = select.locator("option").filter(has_text=self.data["customer_username"])
        expect(option).to_have_count(1)
        select.select_option(option.get_attribute("value"))
        page.get_by_placeholder("Amount (₹)").fill(self.data["amount_raw"])
        page.get_by_placeholder("Bank/UPI reference").fill(reference)
        page.get_by_placeholder("Mode (optional)").fill("UPI")
        page.get_by_role("button", name="Record payment").click()
        expect(page.get_by_text("Payment recorded and awaiting independent verification.")).to_be_visible()
        expect(page.get_by_role("row").filter(has_text=reference).first).to_be_visible()

        verifier = self.open_page()
        self.login(verifier, self.data["accounts"])
        self.goto(verifier, "/admin/payments")
        verify_row = verifier.get_by_role("row").filter(has_text=reference).first
        expect(verify_row).to_be_visible()
        verify_row.get_by_role("button", name="Verify").click()
        expect(verifier.get_by_text(f"Payment {reference} verified.")).to_be_visible()
        expect(verifier.get_by_role("row").filter(has_text=reference).first).to_contain_text("VERIFIED")
        self.data["payment_reference"] = reference

    def test_05_admin_generates_and_customer_views_schedule(self):
        page = self.open_page()
        self.login(page, self.data["admin"])
        self.goto(page, "/admin/cashback")
        select = page.locator("select").first
        option = select.locator("option").filter(has_text=self.data["customer_username"])
        expect(option).to_have_count(1)
        select.select_option(option.get_attribute("value"))
        page.get_by_role("button", name="Generate schedule").click()
        expect(page.get_by_text("Cashback schedule generated.")).to_be_visible()

        customer = self.open_page()
        self.login(customer, self.data["customer_username"])
        self.goto(customer, "/customer/cashback")
        expect(customer.get_by_text(self.data["total_display_plain"], exact=False).first).to_be_visible()
        expect(customer.get_by_text(self.data["monthly_display"], exact=False).first).to_be_visible()
        expect(customer.get_by_text(self.data["final_display"], exact=False).first).to_be_visible()
        expect(customer.locator("tbody tr")).to_have_count(24)

    def test_06_customer_views_statement(self):
        page = self.open_page()
        self.login(page, self.data["customer_username"])
        self.goto(page, "/customer/statements")
        expect(page.get_by_text(self.data["statement_ref"])).to_be_visible()
        expect(page.get_by_role("row").filter(has_text=self.data["statement_ref"]).first).to_contain_text("ISSUED")

    def test_07_customer_downloads_receipt(self):
        run_seed("add-receipt", "--reference", self.data["payment_reference"], "--run-id", self.data["run_id"])
        page = self.open_page()
        self.login(page, self.data["customer_username"])
        self.goto(page, "/customer/transactions")
        row = page.get_by_role("row").filter(has_text=self.data["payment_reference"]).first
        expect(row).to_be_visible()
        with page.expect_download() as download_info:
            row.get_by_role("button", name="Download").click()
        download = download_info.value
        self.assertIsNone(download.failure())
        self.assertIn(self.data["payment_reference"], download.suggested_filename)

    def test_08_agent_leads_are_isolated(self):
        lead_name = f"E2E Lead {self.data['run_id']}"
        page = self.open_page()
        self.login(page, self.data["agent_a"])
        self.goto(page, "/agent/leads")
        page.get_by_label("Full name").fill(lead_name)
        page.get_by_label("Phone").fill("9000000001")
        page.get_by_label("Email").fill(f"{self.data['run_id']}@example.com")
        page.get_by_label("Interested project").select_option(str(self.data["project_id"]))
        page.get_by_label("Notes").fill("Isolated browser lead")
        page.get_by_role("checkbox").check()
        page.get_by_role("button", name="Add lead").click()
        expect(page.get_by_text("Lead added.")).to_be_visible()
        expect(page.get_by_role("row").filter(has_text=lead_name).first).to_be_visible()

        other = self.open_page()
        self.login(other, self.data["agent_b"])
        self.goto(other, "/agent/leads")
        expect(other.get_by_text("No leads yet")).to_be_visible()
        expect(other.get_by_text(lead_name)).to_have_count(0)

    def test_09_admin_approves_cashback_instalment(self):
        page = self.open_page()
        self.login(page, self.data["admin"])
        self.goto(page, "/admin/cashback")
        row = page.locator("tbody tr").filter(has_text=self.data["monthly_display"]).first
        expect(row).to_be_visible()

        row.get_by_role("button", name="Mark due").click()
        page.get_by_role("dialog").get_by_role("button", name="Confirm").click()
        expect(page.get_by_text("Mark instalment due completed.")).to_be_visible()
        row = page.locator("tbody tr").filter(has_text=self.data["monthly_display"]).first
        expect(row).to_contain_text("DUE")

        row.get_by_role("button", name="Submit").click()
        page.get_by_role("dialog").get_by_role("button", name="Confirm").click()
        expect(page.get_by_text("Submit for approval completed.")).to_be_visible()
        row = page.locator("tbody tr").filter(has_text=self.data["monthly_display"]).first
        expect(row).to_contain_text("PENDING APPROVAL")

        row.get_by_role("button", name="Approve").click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_label("Reference").fill(f"E2E-APR-{self.data['run_id']}")
        dialog.get_by_role("button", name="Confirm").click()
        expect(page.get_by_text("Approve instalment completed.")).to_be_visible()
        row = page.locator("tbody tr").filter(has_text=self.data["monthly_display"]).first
        expect(row).to_contain_text("APPROVED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
