from rest_framework.permissions import BasePermission

from apps.accounts.models import User


ROLE_SUPER_ADMIN = "super_admin"
ROLE_PRODUCT_MANAGER = "product_manager"
ROLE_SALES = "sales"
ROLE_CONTENT = "content"


class IsStaff(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


class HasRole(IsStaff):
    allowed_roles = ()

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.user.role in self.allowed_roles or request.user.is_superuser


class CanManageProducts(HasRole):
    allowed_roles = (ROLE_SUPER_ADMIN, ROLE_PRODUCT_MANAGER)


class CanManageOrders(HasRole):
    allowed_roles = (ROLE_SUPER_ADMIN, ROLE_SALES)


class CanManageContent(HasRole):
    allowed_roles = (ROLE_SUPER_ADMIN, ROLE_CONTENT)


class CanManageCollections(HasRole):
    allowed_roles = (ROLE_SUPER_ADMIN, ROLE_PRODUCT_MANAGER, ROLE_CONTENT)


class IsSuperAdmin(HasRole):
    allowed_roles = (ROLE_SUPER_ADMIN,)


def role_for_view(view):
    """Return the permission class appropriate for a view based on its basename."""
    basename = getattr(getattr(view, "basename", None), "basename", "") or ""
    if "order" in basename or "contact-enquir" in basename:
        return CanManageOrders
    if "banner" in basename or "testimonial" in basename or "faq" in basename or "setting" in basename:
        return CanManageContent
    if "staff" in basename or "audit" in basename:
        return IsSuperAdmin
    return CanManageProducts
