"""ثبت مدل‌های محتوا در Django Admin"""
from django.contrib import admin

from content.models import (Announcement, Award, ContactInfo, Event, FAQItem,
                            GalleryImage, GuideFile, JuryMember, NewsArticle,
                            Statistic)


@admin.register(NewsArticle)
class NewsArticleAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'status', 'is_featured', 'is_active', 'published_at']
    list_filter = ['status', 'category', 'is_featured', 'is_active']
    search_fields = ['title', 'summary', 'body']
    prepopulated_fields = {'slug': ('title',)}


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ['title', 'importance', 'pinned', 'status', 'is_active', 'start_at', 'end_at']
    list_filter = ['importance', 'status', 'is_active']
    search_fields = ['title', 'body']


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'start_at', 'end_at', 'location', 'status', 'is_active']
    list_filter = ['status', 'is_active']
    search_fields = ['title', 'description']


@admin.register(Award)
class AwardAdmin(admin.ModelAdmin):
    list_display = ['rank_title', 'amount_text', 'special', 'is_active', 'sort_order']
    list_filter = ['special', 'is_active']
    search_fields = ['rank_title', 'amount_text']


@admin.register(JuryMember)
class JuryMemberAdmin(admin.ModelAdmin):
    list_display = ['photo_thumbnail', 'full_name', 'specialty', 'role_title',
                    'country', 'status', 'is_active', 'sort_order']
    list_filter = ['status', 'is_active', 'country']
    search_fields = ['full_name', 'role_title', 'specialty', 'bio']
    fieldsets = (
        ('اطلاعات داور', {'fields': ('full_name', 'role_title', 'specialty', 'bio', 'country')}),
        ('تصویر داور', {'fields': ('photo',),
                        'description': 'تصویر از کتابخانه رسانه انتخاب می‌شود (بارگذاری از بخش «فایل‌های رسانه‌ای»).'}),
        ('انتشار و ترتیب', {'fields': ('status', 'is_active', 'sort_order')}),
    )
    list_editable = ['is_active', 'sort_order']

    @admin.display(description='تصویر')
    def photo_thumbnail(self, obj):
        from django.utils.html import format_html
        url = None
        try:
            url = obj.photo.file.url if obj.photo and obj.photo.file else None
        except (ValueError, AttributeError):
            url = None
        if url:
            return format_html('<img src="{}" style="width:44px;height:44px;border-radius:50%;object-fit:cover" />', url)
        return '—'


@admin.register(FAQItem)
class FAQItemAdmin(admin.ModelAdmin):
    list_display = ['question', 'category', 'is_active', 'sort_order']
    list_filter = ['is_active', 'category']
    search_fields = ['question', 'answer']


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'album', 'is_active', 'sort_order']
    list_filter = ['album', 'is_active']


@admin.register(GuideFile)
class GuideFileAdmin(admin.ModelAdmin):
    list_display = ['title', 'version', 'download_count', 'is_active', 'sort_order']
    list_filter = ['is_active']


@admin.register(ContactInfo)
class ContactInfoAdmin(admin.ModelAdmin):
    list_display = ['contact_type', 'label', 'value', 'is_active', 'sort_order']
    list_filter = ['contact_type', 'is_active']


@admin.register(Statistic)
class StatisticAdmin(admin.ModelAdmin):
    list_display = ['value', 'label', 'status_text', 'is_active', 'sort_order']
    list_filter = ['is_active']
