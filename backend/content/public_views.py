"""
APIهای عمومی محتوا (بدون احراز هویت، فقط منتشرشده‌ها)
با یک ViewSet عمومی پایه برای کاهش تکرار
"""
from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from core.throttling import PublicReadThrottle


class PublicContentViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    throttle_classes = [PublicReadThrottle]
    throttle_scope = 'public_read'
    published_filter = {}

    def get_queryset(self):
        qs = self.queryset.filter(is_active=True, status='published')
        return qs


from content.models import (Announcement, Award, ContactInfo, Event, FAQItem,
                            GalleryImage, GuideFile, JuryMember, NewsArticle,
                            Statistic)
from content.serializers import (AnnouncementSerializer, AwardSerializer,
                                 ContactInfoSerializer, EventSerializer,
                                 FAQItemSerializer, GalleryImageSerializer,
                                 GuideFileSerializer, JuryMemberSerializer,
                                 NewsArticleSerializer, StatisticSerializer)


class PublicNewsViewSet(PublicContentViewSet):
    """اخبار منتشرشده"""
    queryset = NewsArticle.objects.select_related('image').all()
    serializer_class = NewsArticleSerializer
    filterset_fields = ['category', 'is_featured']
    search_fields = ['title', 'summary', 'body']
    ordering_fields = ['published_at', 'created_at']


class PublicAnnouncementViewSet(PublicContentViewSet):
    """اطلاعیه‌های منتشرشده (در بازه نمایش)"""
    queryset = Announcement.objects.all()
    serializer_class = AnnouncementSerializer
    filterset_fields = ['importance']
    search_fields = ['title', 'body']
    ordering_fields = ['created_at']

    def get_queryset(self):
        from django.utils import timezone
        qs = super().get_queryset()
        now = timezone.now()
        return qs.filter(models_q(now))


def models_q(now):
    from django.db.models import Q
    return (Q(start_at__isnull=True) | Q(start_at__lte=now)) & \
           (Q(end_at__isnull=True) | Q(end_at__gte=now))


class PublicEventViewSet(PublicContentViewSet):
    """رویدادهای منتشرشده"""
    queryset = Event.objects.select_related('image').all()
    serializer_class = EventSerializer
    search_fields = ['title', 'description', 'location']
    ordering_fields = ['start_at']


class PublicAwardViewSet(PublicContentViewSet):
    """جوایز منتشرشده"""
    queryset = Award.objects.all()
    serializer_class = AwardSerializer
    ordering_fields = ['sort_order']


class PublicJuryViewSet(PublicContentViewSet):
    """اعضای هیئت داوران"""
    queryset = JuryMember.objects.select_related('photo').all()
    serializer_class = JuryMemberSerializer
    search_fields = ['full_name', 'role_title']
    ordering_fields = ['sort_order']


class PublicFAQViewSet(PublicContentViewSet):
    """پرسش‌های متداول"""
    queryset = FAQItem.objects.all()
    serializer_class = FAQItemSerializer
    search_fields = ['question', 'answer']
    ordering_fields = ['sort_order']


class PublicGalleryViewSet(PublicContentViewSet):
    """گالری تصاویر"""
    queryset = GalleryImage.objects.select_related('image').all()
    serializer_class = GalleryImageSerializer
    filterset_fields = ['album']
    search_fields = ['title', 'caption']
    ordering_fields = ['sort_order']


class PublicGuideViewSet(PublicContentViewSet):
    """فایل‌های راهنما"""
    queryset = GuideFile.objects.select_related('file').all()
    serializer_class = GuideFileSerializer
    search_fields = ['title', 'description']
    ordering_fields = ['sort_order']


class PublicContactInfoViewSet(PublicContentViewSet):
    """اطلاعات تماس"""
    queryset = ContactInfo.objects.all()
    serializer_class = ContactInfoSerializer
    filterset_fields = ['contact_type']
    ordering_fields = ['sort_order']

    def get_queryset(self):
        return self.queryset.filter(is_active=True)


class PublicStatisticViewSet(PublicContentViewSet):
    """آمار و ارقام"""
    queryset = Statistic.objects.all()
    serializer_class = StatisticSerializer
    ordering_fields = ['sort_order']
