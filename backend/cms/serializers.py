"""سریالایزرهای مدیریت CMS"""
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from cms.models import Page, Section, SectionItem
from core.utils import build_absolute_file_url


class MediaRefMixin(serializers.Serializer):
    """خروجی آدرس مطلق برای فیلدهای رسانه"""
    def get_media_url(self, obj, field):
        media = getattr(obj, field, None)
        if media:
            return build_absolute_file_url(self.context.get('request'), media.file)
        return None


class SectionItemSerializer(MediaRefMixin, serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    video_url = serializers.SerializerMethodField()
    attachment_url = serializers.SerializerMethodField()

    class Meta:
        model = SectionItem
        fields = [
            'id', 'section', 'title', 'subtitle', 'description', 'body_text',
            'image', 'image_url', 'video', 'video_url', 'attachment', 'attachment_url',
            'icon', 'link_url', 'link_text', 'extra_data', 'sort_order', 'is_active',
            'created_at', 'updated_at',
        ]

    def get_image_url(self, obj):
        return self.get_media_url(obj, 'image')

    def get_video_url(self, obj):
        return self.get_media_url(obj, 'video')

    def get_attachment_url(self, obj):
        return self.get_media_url(obj, 'attachment')


class SectionSerializer(MediaRefMixin, serializers.ModelSerializer):
    items = SectionItemSerializer(many=True, read_only=True)
    background_image_url = serializers.SerializerMethodField()
    background_video_url = serializers.SerializerMethodField()
    section_type_label = serializers.CharField(source='get_section_type_display', read_only=True)
    items_count = serializers.SerializerMethodField()

    class Meta:
        model = Section
        fields = [
            'id', 'page', 'title', 'slug', 'section_type', 'section_type_label',
            'content', 'settings', 'background_color', 'background_image',
            'background_image_url', 'background_video', 'background_video_url',
            'css_class', 'sort_order', 'is_active', 'items_count', 'items',
            'created_at', 'updated_at',
        ]

    def get_background_image_url(self, obj):
        return self.get_media_url(obj, 'background_image')

    def get_background_video_url(self, obj):
        return self.get_media_url(obj, 'background_video')

    def get_items_count(self, obj):
        return obj.items.count()

    def validate_background_color(self, value):
        if value and not value.startswith('#'):
            raise serializers.ValidationError(_('رنگ باید با # شروع شود؛ مثلاً #087F78'))
        return value

    def validate_content(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError(_('محتوا باید یک آبجکت JSON باشد.'))
        return value


class PageListSerializer(MediaRefMixin, serializers.ModelSerializer):
    featured_image_url = serializers.SerializerMethodField()
    sections_count = serializers.SerializerMethodField()
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Page
        fields = ['id', 'title', 'slug', 'description', 'status', 'status_label',
                  'featured_image_url', 'is_home', 'sort_order', 'sections_count',
                  'created_at', 'updated_at']
        extra_kwargs = {'slug': {'required': False}}

    def get_featured_image_url(self, obj):
        return self.get_media_url(obj, 'featured_image')

    def get_sections_count(self, obj):
        return obj.sections.count()


class PageDetailSerializer(PageListSerializer):
    sections = serializers.SerializerMethodField()

    class Meta(PageListSerializer.Meta):
        fields = PageListSerializer.Meta.fields + ['seo_title', 'seo_description', 'sections']

    def get_sections(self, obj):
        return SectionSerializer(obj.sections.all(), many=True, context=self.context).data
