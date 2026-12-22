from django.core.exceptions import PermissionDenied

ROLE_PERMISSIONS = {
    "payment.record": {"SALES", "ACCOUNTS", "OWNER", "ADMIN"},
    "payment.verify": {"ACCOUNTS", "OWNER"},
    "payment.reject": {"ACCOUNTS", "OWNER"},
    "payment.reversal.request": {"ACCOUNTS", "OWNER"},
    "payment.reversal.approve": {"OWNER"},
    "approval.legal": {"ADMIN", "OWNER"},
    "approval.financial": {"ACCOUNTS", "OWNER"},
    "plan.activate": {"ADMIN", "OWNER"},
    "plan.deactivate": {"ADMIN", "OWNER"},
    "plan.version": {"ADMIN", "OWNER"},
    # Purchase application workflow
    "purchase.submit": {"CUSTOMER", "AGENT", "SALES", "ADMIN", "OWNER"},
    "purchase.review": {"ADMIN", "SALES", "OWNER"},
    "purchase.approve": {"ADMIN", "OWNER"},
    "purchase.reject": {"ADMIN", "OWNER"},
    # Cashback schedule lifecycle
    "cashback.generate": {"ADMIN", "OWNER", "ACCOUNTS"},
    "cashback.manage": {"ADMIN", "ACCOUNTS", "OWNER"},
    "cashback.approve": {"ADMIN", "OWNER"},
    "cashback.disburse": {"ACCOUNTS", "OWNER"},
    "cashback.reverse": {"OWNER"},
    # Agents / CRM
    "agent.lead.create": {"AGENT", "SALES", "ADMIN", "OWNER"},
    "agent.lead.view": {"AGENT", "SALES", "ADMIN", "OWNER"},
    "agent.lead.assign": {"SALES", "ADMIN", "OWNER"},
    # Reporting / documents
    "report.view": {"ADMIN", "OWNER"},
    "report.reconcile": {"ACCOUNTS", "ADMIN", "OWNER"},
    "document.view": {"CUSTOMER", "AGENT", "DOCUMENTS", "SALES", "ACCOUNTS", "ADMIN", "OWNER"},
    "document.verify": {"DOCUMENTS", "ADMIN", "OWNER"},
    "crm.lead.assign": {"SALES", "ADMIN", "OWNER"},
    "crm.activity.manage": {"AGENT", "SALES", "ADMIN", "OWNER"},
    "crm.site_visit.manage": {"AGENT", "SALES", "ADMIN", "OWNER"},
}


def is_authenticated(user):
    return bool(user) and bool(getattr(user, "is_authenticated", False))


def is_authorized(user, permission):
    if not is_authenticated(user):
        return False
    allowed_roles = ROLE_PERMISSIONS.get(permission)
    if not allowed_roles:
        return False
    if getattr(user, "is_superuser", False):
        return True
    role = getattr(user, "role", None)
    return bool(role) and role in allowed_roles


def require_permission(user, permission):
    if not is_authorized(user, permission):
        raise PermissionDenied(f"User is not authorized for permission: {permission}")


def require_any_permission(user, permissions):
    if not any(is_authorized(user, permission) for permission in permissions):
        raise PermissionDenied("User is not authorized for this operation.")
