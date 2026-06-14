from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminUser(BasePermission):
    """Seuls les admins ont accès."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin_user)


class IsOwnerOrAdmin(BasePermission):
    """Le propriétaire ou un admin peut accéder."""
    def has_object_permission(self, request, view, obj):
        if request.user.is_admin_user:
            return True
        # obj peut être User ou BankAccount
        if hasattr(obj, 'user'):
            return obj.user == request.user
        return obj == request.user