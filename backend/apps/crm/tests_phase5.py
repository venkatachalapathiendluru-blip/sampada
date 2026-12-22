from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.crm.models import Lead, LeadActivity, SiteVisit
from apps.crm.services import add_activity, assign_lead, schedule_site_visit
from apps.projects.models import Project


class CRMWorkflowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="crm-admin", password="pass", role="ADMIN")
        self.agent_a = User.objects.create_user(username="crm-agent-a", password="pass", role="AGENT")
        self.agent_b = User.objects.create_user(username="crm-agent-b", password="pass", role="AGENT")
        self.project = Project.objects.create(name="CRM Project", slug="crm-project", location="Tirupati")
        self.lead = Lead.objects.create(full_name="A Buyer", phone="9876543210", consent_to_contact=True)

    def test_assignment_creates_history_and_prevents_silent_overwrite(self):
        assign_lead(actor=self.admin, lead=self.lead, agent=self.agent_a)
        with self.assertRaises(ValidationError):
            assign_lead(actor=self.admin, lead=self.lead, agent=self.agent_b)
        assign_lead(actor=self.admin, lead=self.lead, agent=self.agent_b, reassign=True, notes="Coverage change")
        self.assertEqual(self.lead.__class__.objects.get(pk=self.lead.pk).agent_id, self.agent_b.pk)
        self.assertEqual(self.lead.assignments.count(), 2)

    def test_agent_activity_is_scoped_to_owner(self):
        assign_lead(actor=self.admin, lead=self.lead, agent=self.agent_a)
        add_activity(actor=self.agent_a, lead=self.lead, activity_type="CALL", summary="Discussed plot size")
        with self.assertRaises(ValidationError):
            add_activity(actor=self.agent_b, lead=self.lead, activity_type="CALL", summary="Unauthorised note")
        self.assertEqual(LeadActivity.objects.count(), 1)

    def test_site_visit_conflict_is_rejected(self):
        assign_lead(actor=self.admin, lead=self.lead, agent=self.agent_a)
        starts = timezone.now() + timedelta(days=1)
        schedule_site_visit(actor=self.agent_a, lead=self.lead, project=self.project, agent=self.agent_a, starts_at=starts)
        other = Lead.objects.create(full_name="Second Buyer", phone="9876543211", consent_to_contact=True, agent=self.agent_a)
        with self.assertRaises(ValidationError):
            schedule_site_visit(actor=self.agent_a, lead=other, project=self.project, agent=self.agent_a, starts_at=starts)
        self.assertEqual(SiteVisit.objects.count(), 1)
