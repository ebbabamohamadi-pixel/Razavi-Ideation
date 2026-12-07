"""ثبت مدل‌های منو در Django Admin"""
from django.contrib import admin

from navigation.models import Menu, MenuItem


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'is_active', 'items_count']

    def items_count(self, obj):
        return obj.items.count()


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ['title', 'menu', 'parent', 'icon', 'href', 'sort_order', 'is_active']
    list_filter = ['menu', 'is_active']
    search_fields = ['title', 'anchor', 'url']
