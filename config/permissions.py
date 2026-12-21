from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminRole(BasePermission):
    """Allow access only to authenticated active users with Admin role or superuser."""

    message = "Administrator privileges are required for this action."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_admin_user)


class IsAdminOrReadOnly(BasePermission):
    """Allow safe read methods to anyone; write methods require Admin role."""

    message = "Administrator privileges are required to modify this resource."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_admin_user)


class IsOwnerOrAdmin(BasePermission):
    """Allow object access only to its owner or an administrator."""

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        if user.is_admin_user:
            return True
        owner = getattr(obj, "user", None)
        return owner == user
