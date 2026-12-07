"""سریالایزر + سرویس تنظیمات سایت"""
from rest_framework import serializers

from core.utils import build_absolute_file_url
from settings_app.models import SiteSetting


class SiteSettingSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()
    favicon_url = serializers.SerializerMethodField()

    class Meta:
        model = SiteSetting
        fields = [
            'id', 'site_name', 'tagline', 'logo', 'logo_url', 'favicon', 'favicon_url',
            'phone', 'email', 'address',
            'primary_color', 'secondary_color', 'font_family',
            'footer_org', 'footer_co', 'footer_copy',
            'cta_title', 'cta_text', 'cta_btn_text', 'cta_btn_link',
            'social_links', 'allowed_upload_extensions', 'max_upload_size_mb',
            'maintenance_mode', 'extra_settings',
            'updated_at',
        ]

    def get_logo_url(self, obj):
        return build_absolute_file_url(self.context.get('request'), obj.logo.file) if obj.logo else None

    def get_favicon_url(self, obj):
        return build_absolute_file_url(self.context.get('request'), obj.favicon.file) if obj.favicon else None

    def validate_social_links(self, value):
        if value and not isinstance(value, dict):
            raise serializers.ValidationError('شبکه‌های اجتماعی باید آبجکت JSON باشد.')
        return value


def public_site_settings(request=None):
    """تنظیمات عمومی سایت — دقیقاً در فرمت فرانت‌اند فعلی (DB key: settings)"""
    s = SiteSetting.get_solo()
    logo_url = build_absolute_file_url(request, s.logo.file) if s.logo else ''
    favicon_url = build_absolute_file_url(request, s.favicon.file) if s.favicon else ''
    return {
        'siteName': s.site_name,
        'logo': logo_url or '',
        'favicon': favicon_url or '',
        'tagline': s.tagline,
        'phone': s.phone,
        'email': s.email,
        'address': s.address,
        'primaryColor': s.primary_color,
        'secondaryColor': s.secondary_color,
        'font': s.font_family,
        'footerOrg': s.footer_org,
        'footerCo': s.footer_co,
        'footerCopy': s.footer_copy,
        'ctaTitle': s.cta_title,
        'ctaText': s.cta_text,
        'ctaBtn': s.cta_btn_text,
        'ctaBtnLink': s.cta_btn_link,
        'socialLinks': s.social_links or {},
        'maintenanceMode': s.maintenance_mode,
    }
