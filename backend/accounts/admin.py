"""ثبت مدل‌ها در Django Admin"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from accounts.models import LoginAttempt, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'role', 'is_active', 'last_login_ip', 'date_joined']
    list_filter = ['role', 'is_active', 'date_joined']
    fieldsets = BaseUserAdmin.fieldsets + (
        ('اطلاعات CMS', {'fields': ('role', 'phone', 'avatar', 'last_login_ip')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('اطلاعات CMS', {'fields': ('role', 'email', 'phone')}),
    )


@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    list_display = ['username', 'ip_address', 'successful', 'created_at']
    list_filter = ['successful', 'created_at']
    search_fields = ['username', 'ip_address']
    readonly_fields = ['username', 'ip_address', 'successful', 'user_agent', 'created_at']

    def has_add_permission(self, request):
        return False
