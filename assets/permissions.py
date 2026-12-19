
from rest_framework.permissions import BasePermission, SAFE_METHODS


def get_user_role(user):
    if not user or not user.is_authenticated:
        return None

    try:
        return user.profile.role
    except Exception:
        return None


def get_user_base(user):
    try:
        return user.profile.base
    except Exception:
        return None


class PublicReadOnlyRolePermission(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True

        role = get_user_role(request.user)
        allowed_roles = getattr(view, "allowed_roles", [])
        return role in allowed_roles

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        role = get_user_role(request.user)

        if role == "ADMIN":
            return True

        base = get_user_base(request.user)

        if base is None:
            return False

        if hasattr(obj, "base_id"):
            return obj.base_id == base.id

        if hasattr(obj, "source_base_id"):
            return (
                obj.source_base_id == base.id
                or obj.destination_base_id == base.id
            )

        if isinstance(obj, type(base)):
            return obj.id == base.id

        return False


class RoleAccessPermission(BasePermission):
    def has_permission(self, request, view):
        role = get_user_role(request.user)
        allowed_roles = getattr(view, "allowed_roles", [])
        return role in allowed_roles

    def has_object_permission(self, request, view, obj):
        role = get_user_role(request.user)

        if role == "ADMIN":
            return True

        base = get_user_base(request.user)

        if base is None:
            return False

        if hasattr(obj, "base_id"):
            return obj.base_id == base.id

        if hasattr(obj, "source_base_id"):
            return (
                obj.source_base_id == base.id
                or obj.destination_base_id == base.id
            )

        if isinstance(obj, type(base)):
            return obj.id == base.id

        return False


class IsPurchaseAllowed(BasePermission):
    def has_permission(self, request, view):
        role = get_user_role(request.user)

        if request.method == "POST":
            return role in ["ADMIN", "LOGISTICS_OFFICER"]

        return role in [
            "ADMIN",
            "BASE_COMMANDER",
            "LOGISTICS_OFFICER",
        ]
