"""سریالایزرهای محتوا — خروجی مدیریت و خروجی عمومی (شکل فرانت‌اند)"""
from rest_framework import serializers

from content.models import (Announcement, Award, ContactInfo, Event, FAQItem,
                            GalleryImage, GuideFile, JuryMember, NewsArticle,
                            Statistic)
from core.utils import build_absolute_file_url


class MediaURLMixin(serializers.Serializer):
    def media_url(self, obj, field):
        media = getattr(obj, field, None)
        return build_absolute_file_url(self.context.get('request'), media.file) if media else None


# ================= مدیریت =================
class NewsArticleSerializer(MediaURLMixin, serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    author_name = serializers.CharField(source='created_by.username', read_only=True, default=None)

    class Meta:
        model = NewsArticle
        fields = ['id', 'title', 'slug', 'category', 'summary', 'body', 'image', 'image_url',
                  'attachments', 'is_featured', 'status', 'status_label', 'published_at',
                  'seo_title', 'seo_description', 'is_active', 'author_name',
                  'created_at', 'updated_at']

    def get_image_url(self, obj):
        return self.media_url(obj, 'image')


class AnnouncementSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    importance_label = serializers.CharField(source='get_importance_display', read_only=True)

    class Meta:
        model = Announcement
        fields = ['id', 'title', 'slug', 'body', 'importance', 'importance_label', 'pinned',
                  'start_at', 'end_at', 'status', 'status_label', 'is_active',
                  'created_at', 'updated_at']


class EventSerializer(MediaURLMixin, serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Event
        fields = ['id', 'title', 'slug', 'description', 'body', 'image', 'image_url',
                  'start_at', 'end_at', 'location', 'registration_url', 'status', 'status_label',
                  'is_active', 'created_at', 'updated_at']

    def get_image_url(self, obj):
        return self.media_url(obj, 'image')


class AwardSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Award
        fields = ['id', 'rank_title', 'amount_text', 'amount_value', 'special', 'description',
                  'icon', 'status', 'status_label', 'is_active', 'sort_order', 'created_at', 'updated_at']


class JuryMemberSerializer(MediaURLMixin, serializers.ModelSerializer):
    photo_url = serializers.SerializerMethodField()
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = JuryMember
        fields = ['id', 'full_name', 'role_title', 'specialty', 'bio', 'photo', 'photo_url',
                  'country', 'status', 'status_label', 'is_active', 'sort_order',
                  'created_at', 'updated_at']

    def get_photo_url(self, obj):
        return self.media_url(obj, 'photo')


class FAQItemSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = FAQItem
        fields = ['id', 'question', 'answer', 'category', 'status', 'status_label',
                  'is_active', 'sort_order', 'created_at', 'updated_at']


class GalleryImageSerializer(MediaURLMixin, serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = GalleryImage
        fields = ['id', 'title', 'image', 'image_url', 'alt_text', 'caption', 'album',
                  'status', 'status_label', 'is_active', 'sort_order', 'created_at', 'updated_at']

    def get_image_url(self, obj):
        return self.media_url(obj, 'image')


class GuideFileSerializer(MediaURLMixin, serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    file_name = serializers.CharField(source='file.original_filename', read_only=True, default=None)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = GuideFile
        fields = ['id', 'title', 'description', 'file', 'file_url', 'file_name', 'version',
                  'download_count', 'status', 'status_label', 'is_active', 'sort_order',
                  'created_at', 'updated_at']

    def get_file_url(self, obj):
        return self.media_url(obj, 'file')


class ContactInfoSerializer(serializers.ModelSerializer):
    contact_type_label = serializers.CharField(source='get_contact_type_display', read_only=True)

    class Meta:
        model = ContactInfo
        fields = ['id', 'contact_type', 'contact_type_label', 'label', 'value', 'icon', 'url',
                  'is_active', 'sort_order', 'created_at', 'updated_at']


class StatisticSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Statistic
        fields = ['id', 'value', 'label', 'status_text', 'icon', 'status', 'status_label',
                  'is_active', 'sort_order', 'created_at', 'updated_at']
