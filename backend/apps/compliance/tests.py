from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, transaction
from django.test import TestCase

from apps.accounts.models import User
from apps.compliance.models import ApprovalRecord, CashbackPlan
from apps.compliance.services import (
    activate_cashback_plan,
    activate_commission_policy,
    deactivate_cashback_plan,
    grant_cashback_approval,
    grant_commission_approval,
)
from apps.core.models import AuditEvent
from apps.partners.models import CommissionPolicy


def make_user(username, role):
    return User.objects.create_user(username=username, password="test-pass-123", role=role)


class ApprovalWorkflowTests(TestCase):
    def setUp(self):
        self.creator = make_user("plan_creator", User.Role.ADMIN)
        self.legal_admin = make_user("legal_admin", User.Role.ADMIN)
        self.legal_admin2 = make_user("legal_admin2", User.Role.ADMIN)
        self.financial = make_user("financial", User.Role.ACCOUNTS)
        self.owner = make_user("owner_approver", User.Role.OWNER)
        self.activator = make_user("owner_activator", User.Role.OWNER)
        self.sales = make_user("sales", User.Role.SALES)

    def make_plan(self, **kwargs):
        return CashbackPlan.objects.create(name="Plan", created_by=self.creator, **kwargs)

    def grant_legal(self, plan, actor=None, reference="LEGAL-REF"):
        return grant_cashback_approval(
            actor=actor or self.legal_admin,
            plan=plan,
            approval_type=ApprovalRecord.ApprovalType.LEGAL,
            reference=reference,
        )

    def grant_financial(self, plan, actor=None, reference="FIN-REF"):
        return grant_cashback_approval(
            actor=actor or self.financial,
            plan=plan,
            approval_type=ApprovalRecord.ApprovalType.FINANCIAL,
            reference=reference,
        )

    def test_valid_approval_is_recorded_and_audited(self):
        plan = self.make_plan()
        approval = self.grant_legal(plan)
        self.assertEqual(approval.approver_id, self.legal_admin.pk)
        self.assertEqual(approval.record_creator_id, self.creator.pk)
        self.assertTrue(
            AuditEvent.objects.filter(
                action="APPROVAL_GRANTED", object_type="CashbackPlan", object_id=str(plan.pk)
            ).exists()
        )

    def test_blank_reference_is_rejected_by_service(self):
        plan = self.make_plan()
        with self.assertRaises(ValidationError):
            self.grant_legal(plan, reference="   ")

    def test_whitespace_wrapped_reference_is_normalized(self):
        plan = self.make_plan()
        approval = self.grant_legal(plan, reference="  LEGAL-REF  ")
        self.assertEqual(approval.reference, "LEGAL-REF")

    def test_unauthorized_approver_is_rejected(self):
        plan = self.make_plan()
        with self.assertRaises(PermissionDenied):
            grant_cashback_approval(
                actor=self.sales,
                plan=plan,
                approval_type=ApprovalRecord.ApprovalType.LEGAL,
                reference="REF",
            )

    def test_creator_cannot_approve_own_record(self):
        plan = self.make_plan()
        with self.assertRaises(ValidationError):
            self.grant_legal(plan, actor=self.creator)

    def test_same_user_cannot_provide_both_approvals(self):
        plan = self.make_plan()
        grant_cashback_approval(
            actor=self.owner, plan=plan, approval_type=ApprovalRecord.ApprovalType.LEGAL, reference="L"
        )
        with self.assertRaises(ValidationError):
            grant_cashback_approval(
                actor=self.owner,
                plan=plan,
                approval_type=ApprovalRecord.ApprovalType.FINANCIAL,
                reference="F",
            )

    def test_duplicate_approval_type_is_rejected(self):
        plan = self.make_plan()
        self.grant_legal(plan)
        with self.assertRaises(ValidationError):
            self.grant_legal(plan, actor=self.legal_admin2, reference="SECOND")

    def test_activation_requires_both_approvals(self):
        plan = self.make_plan()
        self.grant_legal(plan)
        with self.assertRaises(ValidationError):
            activate_cashback_plan(actor=self.activator, plan=plan)

    def test_activation_requires_legal_approval(self):
        plan = self.make_plan()
        self.grant_financial(plan)
        with self.assertRaises(ValidationError):
            activate_cashback_plan(actor=self.activator, plan=plan)

    def test_activation_requires_authorized_actor(self):
        plan = self.make_plan()
        self.grant_legal(plan)
        self.grant_financial(plan)
        with self.assertRaises(PermissionDenied):
            activate_cashback_plan(actor=self.sales, plan=plan)

    def test_valid_two_party_approval_activates_plan_and_audits(self):
        plan = self.make_plan()
        self.grant_legal(plan)
        self.grant_financial(plan)
        activated = activate_cashback_plan(actor=self.activator, plan=plan)
        self.assertEqual(activated.status, CashbackPlan.Status.ACTIVE)
        self.assertTrue(
            AuditEvent.objects.filter(
                action="PLAN_ACTIVATED", object_type="CashbackPlan", object_id=str(plan.pk)
            ).exists()
        )

    def test_legacy_free_text_references_are_not_accepted(self):
        plan = self.make_plan(
            legal_approval_reference="LEGACY-LEGAL",
            financial_approval_reference="LEGACY-FINANCIAL",
        )
        with self.assertRaises(ValidationError):
            activate_cashback_plan(actor=self.activator, plan=plan)

    def test_direct_orm_create_active_plan_is_blocked(self):
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                CashbackPlan.objects.create(name="Sneaky", status=CashbackPlan.Status.ACTIVE, created_by=self.creator)

    def test_direct_bulk_update_to_active_is_blocked(self):
        plan = self.make_plan()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                CashbackPlan.objects.filter(pk=plan.pk).update(status=CashbackPlan.Status.ACTIVE)
        plan.refresh_from_db()
        self.assertEqual(plan.status, CashbackPlan.Status.DRAFT)

    def test_approved_plan_can_be_deactivated_and_audited(self):
        plan = self.make_plan()
        self.grant_legal(plan)
        self.grant_financial(plan)
        activate_cashback_plan(actor=self.activator, plan=plan)
        paused = deactivate_cashback_plan(actor=self.activator, plan=plan, reason="No longer offered")
        self.assertEqual(paused.status, CashbackPlan.Status.PAUSED)
        self.assertTrue(
            AuditEvent.objects.filter(
                action="PLAN_DEACTIVATED", object_type="CashbackPlan", object_id=str(plan.pk)
            ).exists()
        )

    def test_non_active_plan_cannot_be_deactivated(self):
        plan = self.make_plan()
        with self.assertRaises(ValidationError):
            deactivate_cashback_plan(actor=self.activator, plan=plan)

    def test_approvals_cannot_be_added_once_active(self):
        plan = self.make_plan()
        self.grant_legal(plan)
        self.grant_financial(plan)
        activate_cashback_plan(actor=self.activator, plan=plan)
        with self.assertRaises(ValidationError):
            self.grant_legal(plan, actor=self.legal_admin2, reference="LATE")

    def test_approval_records_are_immutable(self):
        plan = self.make_plan()
        approval = self.grant_legal(plan)
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                approval.reference = "TAMPERED"
                approval.save()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                approval.delete()

    def test_direct_orm_whitespace_reference_is_blocked_by_database(self):
        plan = self.make_plan()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                ApprovalRecord.objects.create(
                    approval_type=ApprovalRecord.ApprovalType.LEGAL,
                    approver=self.legal_admin,
                    reference="  ",
                    record_creator=self.creator,
                    cashback_plan=plan,
                )

    def test_direct_orm_empty_reference_is_blocked_by_database(self):
        plan = self.make_plan()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                ApprovalRecord.objects.create(
                    approval_type=ApprovalRecord.ApprovalType.LEGAL,
                    approver=self.legal_admin,
                    reference="",
                    record_creator=self.creator,
                    cashback_plan=plan,
                )

    def test_direct_orm_self_approval_is_blocked_by_database(self):
        plan = self.make_plan()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                ApprovalRecord.objects.create(
                    approval_type=ApprovalRecord.ApprovalType.LEGAL,
                    approver=self.creator,
                    reference="SELF",
                    record_creator=self.creator,
                    cashback_plan=plan,
                )


class CommissionPolicyApprovalTests(TestCase):
    def setUp(self):
        self.creator = make_user("policy_creator", User.Role.ADMIN)
        self.legal_admin = make_user("p_legal", User.Role.ADMIN)
        self.financial = make_user("p_financial", User.Role.ACCOUNTS)
        self.activator = make_user("p_activator", User.Role.OWNER)

    def make_policy(self):
        return CommissionPolicy.objects.create(name="Policy", created_by=self.creator)

    def test_valid_two_party_approval_activates_policy(self):
        policy = self.make_policy()
        grant_commission_approval(
            actor=self.legal_admin, policy=policy, approval_type=ApprovalRecord.ApprovalType.LEGAL, reference="L"
        )
        grant_commission_approval(
            actor=self.financial, policy=policy, approval_type=ApprovalRecord.ApprovalType.FINANCIAL, reference="F"
        )
        activated = activate_commission_policy(actor=self.activator, policy=policy)
        self.assertEqual(activated.status, CommissionPolicy.Status.ACTIVE)

    def test_legacy_free_text_does_not_activate_policy(self):
        policy = self.make_policy()
        policy.legal_approval_reference = "LEGACY"
        policy.financial_approval_reference = "LEGACY"
        policy.save()
        with self.assertRaises(ValidationError):
            activate_commission_policy(actor=self.activator, policy=policy)

    def test_direct_bulk_update_to_active_is_blocked(self):
        policy = self.make_policy()
        with self.assertRaises(DatabaseError):
            with transaction.atomic():
                CommissionPolicy.objects.filter(pk=policy.pk).update(status=CommissionPolicy.Status.ACTIVE)
