"""ویوست‌های مشخص هر ماژول محتوایی"""
from content.models import (Announcement, Award, ContactInfo, Event, FAQItem,
                            GalleryImage, GuideFile, JuryMember, NewsArticle,
                            Statistic)
from content.serializers import (AnnouncementSerializer, AwardSerializer,
                                 ContactInfoSerializer, EventSerializer,
                                 FAQItemSerializer, GalleryImageSerializer,
                                 GuideFileSerializer, JuryMemberSerializer,
                                 NewsArticleSerializer, StatisticSerializer)
from content.views import BaseContentViewSet
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import action
from rest_framework.response import Response

from django.http import FileResponse


class NewsArticleViewSet(BaseContentViewSet):
    """مدیریت اخبار — جستجو، فیلتر دسته/وضعیت، خبر ویژه"""
    queryset = NewsArticle.objects.select_related('image', 'created_by').prefetch_related('attachments').all()
    serializer_class = NewsArticleSerializer
    filterset_fields = ['category', 'status', 'is_active', 'is_featured']
    search_fields = ['title', 'summary', 'body']
    ordering_fields = ['published_at', 'created_at', 'title']


class AnnouncementViewSet(BaseContentViewSet):
    """مدیریت اطلاعیه‌ها — فیلتر اهمیت، سنجاق، بازه نمایش"""
    queryset = Announcement.objects.all()
    serializer_class = AnnouncementSerializer
    filterset_fields = ['importance', 'status', 'is_active', 'pinned']
    search_fields = ['title', 'body']
    ordering_fields = ['created_at', 'title']


class EventViewSet(BaseContentViewSet):
    """مدیریت رویدادها — فیلتر بازه زمانی"""
    queryset = Event.objects.select_related('image').all()
    serializer_class = EventSerializer
    filterset_fields = ['status', 'is_active']
    search_fields = ['title', 'description', 'body', 'location']
    ordering_fields = ['start_at', 'created_at', 'title']


class AwardViewSet(BaseContentViewSet):
    """مدیریت جوایز — ترتیب‌پذیر و تکثیرپذیر"""
    queryset = Award.objects.all()
    serializer_class = AwardSerializer
    filterset_fields = ['status', 'is_active', 'special']
    search_fields = ['rank_title', 'amount_text']
    ordering_fields = ['sort_order', 'amount_value']


class JuryMemberViewSet(BaseContentViewSet):
    """مدیریت اعضای هیئت داوران"""
    queryset = JuryMember.objects.select_related('photo').all()
    serializer_class = JuryMemberSerializer
    filterset_fields = ['status', 'is_active']
    search_fields = ['full_name', 'role_title', 'bio', 'country']
    ordering_fields = ['sort_order', 'full_name']


class FAQItemViewSet(BaseContentViewSet):
    """مدیریت پرسش‌های متداول"""
    queryset = FAQItem.objects.all()
    serializer_class = FAQItemSerializer
    filterset_fields = ['status', 'is_active', 'category']
    search_fields = ['question', 'answer']
    ordering_fields = ['sort_order', 'created_at']


class GalleryImageViewSet(BaseContentViewSet):
    """مدیریت گالری تصاویر — فیلتر آلبوم"""
    queryset = GalleryImage.objects.select_related('image').all()
    serializer_class = GalleryImageSerializer
    filterset_fields = ['status', 'is_active', 'album']
    search_fields = ['title', 'caption', 'alt_text']
    ordering_fields = ['sort_order', 'created_at']


class GuideFileViewSet(BaseContentViewSet):
    """مدیریت فایل‌های راهنما (دریافت راهنمای مسابقه)"""
    queryset = GuideFile.objects.select_related('file').all()
    serializer_class = GuideFileSerializer
    filterset_fields = ['status', 'is_active']
    search_fields = ['title', 'description']
    ordering_fields = ['sort_order', 'created_at']

    @extend_schema(tags=['فایل‌های راهنما'], summary='دانلود فایل راهنما (شمارنده دانلود)')
    @action(detail=True, methods=['get'], url_path='download')
    def download(self, request, pk=None):
        obj = self.get_object()
        if not obj.file:
            return Response({'success': False, 'message': 'فایل هنوز بارگذاری نشده است.'}, status=404)
        type(self).objects.filter(pk=obj.pk).update(download_count=obj.download_count + 1)
        obj.refresh_from_db(fields=['download_count'])
        try:
            return FileResponse(obj.file.open('rb'), content_type=obj.file.mime_type or 'application/octet-stream')
        except (ValueError, FileNotFoundError):
            return Response({'success': False, 'message': 'فایل روی دیسک یافت نشد.'}, status=404)


class ContactInfoViewSet(BaseContentViewSet):
    """مدیریت اطلاعات تماس"""
    queryset = ContactInfo.objects.all()
    serializer_class = ContactInfoSerializer
    filterset_fields = ['contact_type', 'is_active']
    search_fields = ['label', 'value']
    ordering_fields = ['sort_order']
    publishable = False


class StatisticViewSet(BaseContentViewSet):
    """مدیریت آمار و ارقام"""
    queryset = Statistic.objects.all()
    serializer_class = StatisticSerializer
    filterset_fields = ['status', 'is_active']
    search_fields = ['value', 'label', 'status_text']
    ordering_fields = ['sort_order']
