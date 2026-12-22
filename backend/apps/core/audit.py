from django.core.exceptions import ValidationError

from .models import AuditEvent


def record_audit_event(
    *,
    actor,
    action,
    object_type,
    object_id,
    previous_state=None,
    new_state=None,
    reason="",
    reference="",
    summary="",
    actor_label="",
):
    if not action:
        raise ValidationError("Audit action is required.")
    if not object_type:
        raise ValidationError("Audit object_type is required.")
    if object_id is None or str(object_id) == "":
        raise ValidationError("Audit object_id is required.")
    resolved_actor = actor if getattr(actor, "is_authenticated", False) else None
    if resolved_actor is not None and not actor_label:
        actor_label = getattr(resolved_actor, "username", "") or ""
    return AuditEvent.objects.create(
        actor=resolved_actor,
        actor_label=actor_label,
        action=action,
        object_type=object_type,
        object_id=str(object_id),
        previous_state=previous_state,
        new_state=new_state,
        reason=reason or "",
        reference=reference or "",
        summary=summary or "",
    )
