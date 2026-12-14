from rest_framework import permissions


def is_admin_user(user):
    """Return True when the authenticated user has Admin privileges."""
    if not user or not user.is_authenticated:
        return False
    return user.is_superuser or user.groups.filter(name='Admin').exists()


def get_user_role(user):
    """Return normalized role string ('admin' or 'staff') for the user."""
    if is_admin_user(user):
        return 'admin'
    if user and user.is_authenticated:
        return 'staff'
    return 'anonymous'


class IsAuthenticatedStaffOrAdmin(permissions.BasePermission):
    """Allow access to authenticated Staff or Admin users."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)


class IsAdminOrReadOnly(permissions.BasePermission):
    """Allow read operations for Staff/Admin, write operations for Admin only."""

    message = 'Administrator privileges are required to modify this resource.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return is_admin_user(request.user)


class IsAdminOnly(permissions.BasePermission):
    """Allow access exclusively to Admin users."""

    message = 'Administrator privileges are required for this action.'

    def has_permission(self, request, view):
        return is_admin_user(request.user)
