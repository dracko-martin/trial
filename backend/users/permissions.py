from rest_framework.permissions import BasePermission

class IsScientist(BasePermission):
    """
    Allows access only to users with the 'scientist' role.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role == 'scientist'
