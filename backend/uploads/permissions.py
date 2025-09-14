from rest_framework.permissions import BasePermission

class IsScientist(BasePermission):
    """
    Allows access only to users with role = scientist.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == "scientist")
