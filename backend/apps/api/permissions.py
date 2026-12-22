from rest_framework.permissions import BasePermission, SAFE_METHODS


def has_role(user, *roles):
    if not (user and getattr(user, "is_authenticated", False)):
        return False
    if getattr(user, "is_superuser", False):
        return True
    return getattr(user, "role", None) in roles


class RolePermission(BasePermission):
    allowed_roles = ()

    def has_permission(self, request, view):
        return has_role(request.user, *self.allowed_roles)


class IsCustomer(RolePermission):
    allowed_roles = ("CUSTOMER",)


class IsAgent(RolePermission):
    allowed_roles = ("AGENT", "SALES")


class IsDeveloper(RolePermission):
    allowed_roles = ("DEVELOPER",)


class IsAdminRole(RolePermission):
    allowed_roles = ("ADMIN", "OWNER")


class IsSalesOrAdmin(RolePermission):
    allowed_roles = ("SALES", "ADMIN", "OWNER")


class IsAccountsOrAdmin(RolePermission):
    allowed_roles = ("ACCOUNTS", "ADMIN", "OWNER")


class IsAccountsOrOwner(RolePermission):
    allowed_roles = ("ACCOUNTS", "OWNER")


class IsCashbackOps(RolePermission):
    allowed_roles = ("ADMIN", "ACCOUNTS", "OWNER")


class IsOwnerRole(RolePermission):
    allowed_roles = ("OWNER",)


class IsStaffRole(RolePermission):
    allowed_roles = ("SALES", "ACCOUNTS", "DOCUMENTS", "ADMIN", "OWNER")


class IsLeadViewer(RolePermission):
    allowed_roles = ("AGENT", "SALES", "ADMIN", "OWNER")


class IsPaymentRecorder(RolePermission):
    allowed_roles = ("SALES", "ACCOUNTS", "ADMIN", "OWNER")


class IsDocumentReviewer(RolePermission):
    allowed_roles = ("DOCUMENTS", "ADMIN", "OWNER")


class IsReportingOps(RolePermission):
    allowed_roles = ("ACCOUNTS", "ADMIN", "OWNER")


class ReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS
