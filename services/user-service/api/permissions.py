"""User Service — RBAC Permissions."""
from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """Chỉ cho phép Admin."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'admin'


class IsStaff(BasePermission):
    """Cho phép Admin hoặc Staff."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ('admin', 'staff')


class IsCustomer(BasePermission):
    """Cho phép Customer."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'customer'


class IsOwnerOrAdmin(BasePermission):
    """Cho phép chủ sở hữu hoặc Admin."""
    def has_object_permission(self, request, view, obj):
        return request.user.role == 'admin' or obj.id == request.user.id
