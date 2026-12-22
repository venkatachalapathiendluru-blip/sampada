from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.permissions import require_permission
from apps.core.audit import record_audit_event

from .models import Lead, LeadActivity, LeadAssignment, SiteVisit


def _can_manage(user):
    require_permission(user, "crm.lead.assign")


@transaction.atomic
def assign_lead(*, actor, lead, agent, notes="", reassign=False):
    _can_manage(actor)
    locked = Lead.objects.select_for_update().get(pk=lead.pk)
    if locked.agent_id and locked.agent_id != agent.pk and not reassign:
        raise ValidationError("This lead is already owned. Use an authorized reassignment.")
    previous = locked.agent_id
    locked.agent = agent
    locked.assigned_agent_label = agent.get_full_name() or agent.username
    if locked.status == Lead.Status.NEW:
        locked.status = Lead.Status.ASSIGNED
    locked.save(update_fields=["agent", "assigned_agent_label", "status", "updated_at"])
    LeadAssignment.objects.create(lead=locked, agent=agent, assigned_by=actor, notes=notes)
    record_audit_event(
        actor=actor, action="CRM_LEAD_ASSIGNED", object_type="Lead", object_id=locked.pk,
        previous_state={"agent_id": previous}, new_state={"agent_id": agent.pk}, reason=notes,
    )
    return locked


@transaction.atomic
def add_activity(*, actor, lead, activity_type, summary, occurred_at=None, next_action="", next_follow_up_at=None):
    require_permission(actor, "crm.activity.manage")
    lead = Lead.objects.get(pk=lead.pk)
    if lead.agent_id and lead.agent_id != actor.pk and getattr(actor, "role", None) == "AGENT":
        raise ValidationError("Agents can only add activity to their assigned leads.")
    activity = LeadActivity.objects.create(
        lead=lead, agent=actor, activity_type=activity_type,
        occurred_at=occurred_at or timezone.now(), summary=summary,
        next_action=next_action, next_follow_up_at=next_follow_up_at,
    )
    lead.last_contacted_at = activity.occurred_at
    if next_follow_up_at:
        lead.next_follow_up_at = next_follow_up_at
        lead.status = Lead.Status.FOLLOW_UP_REQUIRED
    lead.save(update_fields=["last_contacted_at", "next_follow_up_at", "status", "updated_at"])
    return activity


@transaction.atomic
def schedule_site_visit(*, actor, lead, project, agent, starts_at, ends_at=None, location=""):
    require_permission(actor, "crm.site_visit.manage")
    if getattr(actor, "role", None) == "AGENT" and agent.pk != actor.pk:
        raise ValidationError("Agents may schedule visits only for themselves.")
    if ends_at and ends_at <= starts_at:
        raise ValidationError("Site visit end time must be after the start time.")
    visit_end = ends_at or (starts_at + timedelta(hours=1))
    conflict = SiteVisit.objects.filter(
        agent=agent, status__in=[SiteVisit.Status.SCHEDULED, SiteVisit.Status.CONFIRMED]
    ).filter(Q(starts_at__lt=visit_end) & (Q(ends_at__isnull=True) | Q(ends_at__gt=starts_at))).exists()
    if conflict:
        raise ValidationError("The agent already has a site visit in this time window.")
    if SiteVisit.objects.filter(lead=lead, status__in=[SiteVisit.Status.SCHEDULED, SiteVisit.Status.CONFIRMED], starts_at=starts_at).exists():
        raise ValidationError("This lead already has a site visit at that time.")
    visit = SiteVisit.objects.create(
        lead=lead, customer_id=None, project=project, agent=agent,
        starts_at=starts_at, ends_at=ends_at, meeting_location=location,
    )
    lead.status = Lead.Status.SITE_VISIT_SCHEDULED
    lead.save(update_fields=["status", "updated_at"])
    return visit
