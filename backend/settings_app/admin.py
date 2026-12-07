from django.contrib import admin

from settings_app.models import SiteSetting


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = ['site_name', 'email', 'primary_color', 'maintenance_mode', 'updated_at']

    def has_add_permission(self, request):
        return not SiteSetting.objects.exists()

    def has_delete_permission(self, request):
        return False
