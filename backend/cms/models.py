"""مدل‌های CMS: صفحات، سکشن‌های انعطاف‌پذیر و آیتم‌های سکشن"""
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import (OrderedModel, PublishableModel, SEOModel,
                         TimeStampedModel, UserStampedModel)


class SectionType(models.TextChoices):
    """انواع سکشن — قابل توسعه (هر نوع، کامپوننت مخصوص خودش را در فرانت‌اند دارد)"""
    TEXT_BLOCKS = 'text-blocks', 'متن‌های چندگانه'
    CONTENT_LIST = 'content-list', 'لیست محتوا'
    TIMELINE = 'timeline', 'جدول زمانی'
    DOCUMENTS = 'documents', 'اسناد و نقشه‌ها (فایل)'
    PRIZES = 'prizes', 'جوایز'
    JURY = 'jury', 'هیئت داوران'
    FAQ = 'faq', 'پرسش‌های متداول'
    GALLERY = 'gallery', 'گالری تصاویر'
    NEWS = 'news', 'اخبار'
    EVENTS = 'events', 'رویدادها'
    STATISTICS = 'statistics', 'آمار و ارقام'
    SERVICES = 'services', 'خدمات'
    CARDS = 'cards', 'کارت‌ها'
    VIDEO = 'video', 'ویدئو'
    AWARDS = 'awards', 'جوایز ویژه'
    CONTACT = 'contact', 'تماس'
    CUSTOM = 'custom', 'سفارشی'


class Page(TimeStampedModel, UserStampedModel, PublishableModel, SEOModel):
    """صفحات سایت — هر صفحه می‌تواند تعداد نامحدودی سکشن داشته باشد"""
    title = models.CharField(_('عنوان'), max_length=255)
    slug = models.SlugField(_('شناسه (Slug)'), max_length=255, unique=True, allow_unicode=True,
                            db_index=True)
    description = models.TextField(_('توضیحات'), blank=True)
    featured_image = models.ForeignKey('media_library.MediaFile', verbose_name=_('تصویر شاخص'),
                                       on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name='page_featured_images')
    sort_order = models.PositiveIntegerField(_('ترتیب'), default=0, db_index=True)
    is_home = models.BooleanField(_('صفحه اصلی'), default=False,
                                  help_text=_('صفحه اصلی سایت — فقط یک صفحه می‌تواند اصلی باشد'))

    class Meta:
        verbose_name = _('صفحه')
        verbose_name_plural = _('صفحات')
        ordering = ['sort_order', 'created_at']

    def __str__(self):
        return f'{self.title} ({self.slug})'

    def save(self, *args, **kwargs):
        from core.utils import unique_slugify
        if not self.slug:
            self.slug = unique_slugify(Page, self.title, instance=self)
        # فقط یک صفحه اصلی
        if self.is_home:
            Page.objects.exclude(pk=self.pk).filter(is_home=True).update(is_home=False)
        super().save(*args, **kwargs)


class Section(TimeStampedModel, OrderedModel):
    """
    سکشن‌های صفحه — ساختار انعطاف‌پذیر:
    - فیلدهای استاندارد دیتابیس برای اطلاعات اصلی و روابط
    - JSONField برای تنظیمات اختصاصی هر نوع سکشن
    - آیتم‌های فرزند در مدل SectionItem
    """
    page = models.ForeignKey(Page, verbose_name=_('صفحه'), on_delete=models.CASCADE,
                             related_name='sections')
    title = models.CharField(_('عنوان سکشن'), max_length=255)
    slug = models.SlugField(_('شناسه سکشن (لنگر)'), max_length=120, allow_unicode=True, db_index=True,
                            help_text=_('شناسه یکتا در صفحه — برای لینک لنگر (#gallery) و منو'))
    section_type = models.CharField(_('نوع سکشن'), max_length=30, choices=SectionType.choices,
                                    default=SectionType.CUSTOM, db_index=True)
    content = models.JSONField(_('محتوای مستقیم (JSON)'), default=dict, blank=True,
                               help_text=_('ساختار مستقیم محتوا؛ اگر آیتم فرزند تعریف شود، بر این مقدار اولویت دارد'))
    settings = models.JSONField(_('تنظیمات اختصاصی سکشن'), default=dict, blank=True)
    background_color = models.CharField(_('رنگ پس‌زمینه'), max_length=9, blank=True)
    background_image = models.ForeignKey('media_library.MediaFile', verbose_name=_('تصویر پس‌زمینه'),
                                         on_delete=models.SET_NULL, null=True, blank=True,
                                         related_name='section_background_images')
    background_video = models.ForeignKey('media_library.MediaFile', verbose_name=_('ویدئوی پس‌زمینه'),
                                         on_delete=models.SET_NULL, null=True, blank=True,
                                         related_name='section_background_videos')
    css_class = models.CharField(_('کلاس CSS سفارشی'), max_length=255, blank=True)
    is_active = models.BooleanField(_('فعال'), default=True, db_index=True)

    class Meta:
        verbose_name = _('سکشن')
        verbose_name_plural = _('سکشن‌ها')
        ordering = ['sort_order']
        constraints = [
            models.UniqueConstraint(fields=['page', 'slug'], name='unique_section_slug_per_page'),
        ]

    def __str__(self):
        return f'{self.title} ({self.section_type})'

    def save(self, *args, **kwargs):
        from core.utils import unique_slugify
        if not self.slug:
            base = self.title
            self.slug = unique_slugify(
                Section.objects.filter(page=self.page), base, instance=self,
                max_length=110)
        super().save(*args, **kwargs)


class SectionItem(TimeStampedModel, OrderedModel):
    """
    آیتم‌های فرزند سکشن — محتوای متنوع (عنوان، توضیحات، تصویر، ویدئو، دکمه، لینک، آیکون، فایل پیوست)
    فرانت‌اند بر اساس section_type کامپوننت مناسب را رندر می‌کند.
    """
    section = models.ForeignKey(Section, verbose_name=_('سکشن'), on_delete=models.CASCADE,
                                related_name='items')
    title = models.CharField(_('عنوان'), max_length=255, blank=True)
    subtitle = models.CharField(_('زیرعنوان'), max_length=255, blank=True)
    description = models.TextField(_('توضیحات'), blank=True)
    body_text = models.TextField(_('متن اصلی'), blank=True)
    image = models.ForeignKey('media_library.MediaFile', verbose_name=_('تصویر'),
                              on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='section_item_images')
    video = models.ForeignKey('media_library.MediaFile', verbose_name=_('ویدئو'),
                              on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='section_item_videos')
    attachment = models.ForeignKey('media_library.MediaFile', verbose_name=_('فایل پیوست'),
                                   on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='section_item_attachments')
    icon = models.CharField(_('آیکون (ایموجی/نام)'), max_length=64, blank=True)
    link_url = models.CharField(_('آدرس لینک'), max_length=500, blank=True)
    link_text = models.CharField(_('متن دکمه/لینک'), max_length=255, blank=True)
    extra_data = models.JSONField(_('داده‌های تکمیلی'), default=dict, blank=True)
    is_active = models.BooleanField(_('فعال'), default=True, db_index=True)

    class Meta:
        verbose_name = _('آیتم سکشن')
        verbose_name_plural = _('آیتم‌های سکشن')
        ordering = ['sort_order']

    def __str__(self):
        return f'{self.title or f"آیتم #{self.pk}"} — {self.section.title}'
