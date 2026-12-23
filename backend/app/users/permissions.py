from rest_framework.permissions import BasePermission


class RolePermission(BasePermission):
    role = None

    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.is_active and request.user.role == self.role)


class IsAdmin(RolePermission):
    role = "ADMIN"


class IsAgent(RolePermission):
    role = "AGENT"

    def has_permission(self, request, view):
        return super().has_permission(request, view) and bool(
            request.user.agency_id and request.user.agency.is_active
        )


class IsDriver(RolePermission):
    role = "DRIVER"
