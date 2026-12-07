"""مدل‌های پایه مشترک (Mixinها) — همه اپ‌ها از این‌ها ارث‌بری می‌کنند."""
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class TimeStampedModel(models.Model):
    """زمان ایجاد و آخرین بروزرسانی"""
    created_at = models.DateTimeField(_('زمان ایجاد'), auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(_('زمان بروزرسانی'), auto_now=True)

    class Meta:
        abstract = True


class UserStampedModel(models.Model):
    """کاربر ایجادکننده و ویرایشکننده (برای audit trail)"""
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_('ایجادکننده'),
        on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_('آخرین ویرایشگر'),
        on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )

    class Meta:
        abstract = True


class OrderedModel(models.Model):
    """ترتیب نمایش — مرتب‌سازی امن از طریق API"""
    sort_order = models.PositiveIntegerField(_('ترتیب نمایش'), default=0, db_index=True)

    class Meta:
        abstract = True
        ordering = ['sort_order']

    @classmethod
    def next_order(cls, queryset=None):
        """بزرگ‌ترین ترتیب + ۱ برای افزودن آیتم جدید در انتها"""
        qs = queryset if queryset is not None else cls.objects.all()
        agg = qs.aggregate(max_order=models.Max('sort_order'))
        return (agg['max_order'] or 0) + 1


class PublishableModel(models.Model):
    """وضعیت انتشار: پیش‌نویس / منتشر شده / بایگانی"""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'پیش‌نویس'
        PUBLISHED = 'published', 'منتشر شده'
        ARCHIVED = 'archived', 'بایگانی'

    status = models.CharField(_('وضعیت انتشار'), max_length=20, choices=Status.choices,
                              default=Status.DRAFT, db_index=True)
    published_at = models.DateTimeField(_('زمان انتشار'), null=True, blank=True)

    class Meta:
        abstract = True

    @property
    def is_published(self):
        return self.status == self.Status.PUBLISHED

    def publish(self):
        self.status = self.Status.PUBLISHED
        if not self.published_at:
            self.published_at = timezone.now()
        self.save(update_fields=['status', 'published_at'])

    def unpublish(self):
        self.status = self.Status.DRAFT
        self.save(update_fields=['status'])


class SEOModel(models.Model):
    """فیلدهای سئو"""
    seo_title = models.CharField(_('عنوان سئو'), max_length=255, blank=True)
    seo_description = models.TextField(_('توضیحات سئو'), blank=True)

    class Meta:
        abstract = True
