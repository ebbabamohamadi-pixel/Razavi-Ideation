"""مدل‌های کتابخانه رسانه — همه تصاویر/ویدئوها/فایل‌های سایت مرکزی مدیریت می‌شوند"""
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.file_security import media_file_upload_path
from core.models import TimeStampedModel


class MediaCategory(TimeStampedModel):
    """دسته‌بندی فایل‌های رسانه‌ای"""
    name = models.CharField(_('نام دسته'), max_length=100)
    slug = models.SlugField(_('شناسه'), max_length=120, unique=True, allow_unicode=True)
    description = models.TextField(_('توضیحات'), blank=True)

    class Meta:
        verbose_name = _('دسته رسانه')
        verbose_name_plural = _('دسته‌های رسانه')
        ordering = ['name']

    def __str__(self):
        return self.name


class MediaFile(TimeStampedModel):
    """فایل رسانه‌ای مرکزی — همه فیلدهای تصویر/ویدئو/سند سایت به این مدل اشاره می‌کنند"""

    class MediaType(models.TextChoices):
        IMAGE = 'image', 'تصویر'
        VIDEO = 'video', 'ویدئو'
        AUDIO = 'audio', 'صوت'
        DOCUMENT = 'document', 'سند'
        ARCHIVE = 'archive', 'آرشیو'
        OTHER = 'other', 'سایر'

    file = models.FileField(_('فایل'), upload_to=media_file_upload_path, max_length=500)
    original_filename = models.CharField(_('نام اصلی فایل'), max_length=255, blank=True)
    title = models.CharField(_('عنوان'), max_length=255, blank=True)
    alt_text = models.CharField(_('متن جایگزین تصویر (Alt)'), max_length=255, blank=True)
    caption = models.TextField(_('توضیح کوتاه'), blank=True)
    description = models.TextField(_('توضیحات'), blank=True)

    media_type = models.CharField(_('نوع رسانه'), max_length=20, choices=MediaType.choices,
                                  default=MediaType.OTHER, db_index=True)
    mime_type = models.CharField(_('نوع MIME'), max_length=100, blank=True)
    file_size = models.PositiveBigIntegerField(_('حجم فایل (بایت)'), default=0)
    width = models.PositiveIntegerField(_('عرض تصویر'), null=True, blank=True)
    height = models.PositiveIntegerField(_('ارتفاع تصویر'), null=True, blank=True)
    thumbnail = models.ImageField(_('تصویر بندانگشتی'), upload_to='media/thumbnails/%Y/%m/',
                                  null=True, blank=True, max_length=500)
    checksum = models.CharField(_('چک‌سام (SHA-256)'), max_length=64, blank=True, db_index=True)

    category = models.ForeignKey(MediaCategory, verbose_name=_('دسته'), on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name='files')
    uploaded_by = models.ForeignKey('accounts.User', verbose_name=_('بارگذاریکننده'),
                                    on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='uploaded_media')
    is_public = models.BooleanField(_('عمومی'), default=True,
                                    help_text=_('فایل‌های غیرعمومی فقط از طریق API احرازهویت‌شده دانلود می‌شوند'))

    class Meta:
        verbose_name = _('فایل رسانه')
        verbose_name_plural = _('فایل‌های رسانه')
        ordering = ['-created_at']

    def __str__(self):
        return self.title or self.original_filename or f'فایل #{self.pk}'

    @property
    def file_extension(self):
        if self.original_filename and '.' in self.original_filename:
            return self.original_filename.rsplit('.', 1)[-1].lower()
        return ''

    def human_readable_size(self):
        size = self.file_size
        for unit in ('بایت', 'کیلوبایت', 'مگابایت', 'گیگابایت'):
            if size < 1024 or unit == 'گیگابایت':
                return f'{size:.1f} {unit}' if unit != 'بایت' else f'{int(size)} {unit}'
            size /= 1024
        return f'{size:.1f} گیگابایت'
