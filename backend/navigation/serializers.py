"""سریالایزرهای منو"""
from rest_framework import serializers

from navigation.models import Menu, MenuItem


class MenuItemSerializer(serializers.ModelSerializer):
    href = serializers.CharField(read_only=True)
    page_slug = serializers.CharField(source='page.slug', read_only=True, default=None)
    menu_code = serializers.CharField(source='menu.code', read_only=True)

    class Meta:
        model = MenuItem
        fields = ['id', 'menu', 'menu_code', 'parent', 'title', 'icon', 'page', 'page_slug',
                  'anchor', 'url', 'href', 'open_in_new_tab', 'sort_order', 'is_active',
                  'created_at', 'updated_at']

    def validate(self, data):
        # در به‌روزرسانی جزئی (PATCH) فیلدهای ارسال‌نشده از نمونه موجود خوانده می‌شوند
        existing = self.instance
        url = data.get('url', getattr(existing, 'url', '') if existing else '')
        page = data.get('page', getattr(existing, 'page', None) if existing else None)
        anchor = data.get('anchor', getattr(existing, 'anchor', '') if existing else '')
        if not url and not page and not anchor:
            raise serializers.ValidationError(
                'حداقل یکی از فیلدهای url / page / anchor باید مقدار داشته باشد.')
        return data


class MenuSerializer(serializers.ModelSerializer):
    items_count = serializers.SerializerMethodField()

    class Meta:
        model = Menu
        fields = ['id', 'name', 'code', 'description', 'is_active', 'items_count']

    def get_items_count(self, obj):
        return obj.items.count()
