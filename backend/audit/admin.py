from django.contrib import admin

from audit.models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'action', 'model_name', 'object_id', 'ip_address', 'created_at']
    list_filter = ['action', 'created_at']
    search_fields = ['username_snapshot', 'object_repr', 'object_id']
    readonly_fields = ['user', 'username_snapshot', 'action', 'model_name', 'object_id',
                       'object_repr', 'changes', 'ip_address', 'user_agent', 'created_at']

    def has_add_permission(self, request):
        return False
