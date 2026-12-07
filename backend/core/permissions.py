"""
کلاس‌های دسترسی نقش‌محور — مجوزها همیشه سمت سرور اعمال می‌شوند.
هیچ کاربری صرفاً با دستکاری فرانت‌اند نمی‌تواند به عملیات غیرمجاز دسترسی پیدا کند.
"""
from rest_framework.permissions import SAFE_METHODS, BasePermission

from core import roles


class RolePermission(BasePermission):
    """
    کلاس پایه — نقش‌های مجاز را با subclass یا attribute تعیین کنید:
        class MyPermission(RolePermission):
            allowed_roles = [roles.ADMIN, roles.EDITOR]
        # یا در لحظه: RolePermission(allowed_roles=(roles.ADMIN,))
    نقش super_admin همیشه مجاز است.
    """
    allowed_roles = None  # None = همه کاربران احرازهویت‌شده

    def __init__(self, allowed_roles=None):
        if allowed_roles is not None:
            self.allowed_roles = tuple(allowed_roles)

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if self.allowed_roles is None:
            return True
        if user.is_superuser or user.role == roles.SUPER_ADMIN:
            return True
        return user.role in self.allowed_roles


def role_required(*minimum_or_exact_roles):
    """
    Factory: کلاس RolePermission محدود به نقش‌های داده‌شده.
    خروجی «کلاس» است (نه نمونه) تا در permission_classes بدون پرانتز استفاده شود:
        permission_classes = [IsAuthenticated, role_required(roles.ADMIN)]
    """
    return type(
        'RoleRequired',
        (RolePermission,),
        {'allowed_roles': tuple(minimum_or_exact_roles)},
    )


# ---------- ترکیب‌های پرکاربرد ----------
IsSuperAdmin = role_required(roles.SUPER_ADMIN)
"""فقط مدیر ارشد سیستم"""

IsAdminOrAbove = role_required(roles.ADMIN)
"""مدیر ارشد + مدیر (مدیریت کاربران، تنظیمات حساس)"""

CanManageContent = role_required(roles.ADMIN, roles.CONTENT_MANAGER, roles.EDITOR)
"""تیم محتوا: مدیر ارشد، مدیر، مدیر محتوا، ویراستار"""

CanManageMedia = role_required(roles.ADMIN, roles.MEDIA_MANAGER, roles.CONTENT_MANAGER)
"""تیم رسانه: مدیر ارشد، مدیر، مدیر رسانه، مدیر محتوا (آپلود برای محتوا)"""

IsStaffRole = role_required(*roles.ROLE_ORDER)
"""هر نقش پنل مدیریت (همه کاربران لاگین‌شده چون فقط با نقش ساخته می‌شوند)"""


class ReadOnlyToPublic(BasePermission):
    """عمومی فقط خواندنی؛ نوشتن نیازمند دسترسی مدیریت"""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return bool(user and user.is_authenticated)


class IsSuperAdminOrReadOnly(BasePermission):
    """نوشتن فقط برای مدیر ارشد؛ بقیه فقط خواندن"""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return user.is_superuser or user.role == roles.SUPER_ADMIN


class CanDeleteContent(BasePermission):
    """حذف: همه به‌جز ویراستار (در ماتریس دسترسی نیز اعمال شده)"""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser or user.role == roles.SUPER_ADMIN:
            return True
        return user.role in (roles.ADMIN, roles.CONTENT_MANAGER, roles.MEDIA_MANAGER)
