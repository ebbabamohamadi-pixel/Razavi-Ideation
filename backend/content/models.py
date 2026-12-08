"""
مدل‌های بخش‌های محتوایی سایت:
اخبار، اطلاعیه‌ها، رویدادها، جوایز، اعضای هیئت داوران، پرسش‌های متداول،
گالری تصاویر، فایل‌های راهنما، اطلاعات تماس، آمار و ارقام
"""
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.models import (OrderedModel, PublishableModel, SEOModel,
                         TimeStampedModel, UserStampedModel)


class ContentViewMixin(models.Model):
    """فیلدهای مشترک ماژول‌های محتوایی"""
    is_active = models.BooleanField(_('فعال'), default=True, db_index=True)

    class Meta:
        abstract = True


# ============================================================
#  اخبار
# ============================================================
class NewsArticle(TimeStampedModel, UserStampedModel, PublishableModel, SEOModel, ContentViewMixin):
    category = models.CharField(_('دسته‌بندی'), max_length=100, blank=True, db_index=True)
    title = models.CharField(_('عنوان'), max_length=255)
    slug = models.SlugField(_('شناسه'), max_length=255, unique=True, allow_unicode=True)
    summary = models.TextField(_('خلاصه'), blank=True)
    body = models.TextField(_('متن کامل'))
    image = models.ForeignKey('media_library.MediaFile', verbose_name=_('تصویر شاخص'),
                              on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='news_images')
    attachments = models.ManyToManyField('media_library.MediaFile', verbose_name=_('فایل‌های پیوست'),
                                         blank=True, related_name='news_attachments')
    is_featured = models.BooleanField(_('خبر ویژه'), default=False)
    published_at = models.DateTimeField(_('زمان انتشار'), null=True, blank=True)

    class Meta:
        verbose_name = _('خبر')
        verbose_name_plural = _('اخبار')
        ordering = ['-published_at', '-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        from core.utils import unique_slugify
        if not self.slug:
            self.slug = unique_slugify(NewsArticle, self.title, instance=self)
        if self.status == self.Status.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)


# ============================================================
#  اطلاعیه‌ها
# ============================================================
class Announcement(TimeStampedModel, UserStampedModel, PublishableModel, ContentViewMixin):
    class Importance(models.TextChoices):
        NORMAL = 'normal', 'معمولی'
        IMPORTANT = 'important', 'مهم'
        URGENT = 'urgent', 'فوری'

    title = models.CharField(_('عنوان اطلاعیه'), max_length=255)
    slug = models.SlugField(_('شناسه'), max_length=255, unique=True, allow_unicode=True)
    body = models.TextField(_('متن اطلاعیه'))
    importance = models.CharField(_('اهمیت'), max_length=20, choices=Importance.choices,
                                  default=Importance.NORMAL, db_index=True)
    pinned = models.BooleanField(_('سنجاق شده (بالای لیست)'), default=False)
    start_at = models.DateTimeField(_('نمایش از'), null=True, blank=True)
    end_at = models.DateTimeField(_('نمایش تا'), null=True, blank=True)

    class Meta:
        verbose_name = _('اطلاعیه')
        verbose_name_plural = _('اطلاعیه‌ها')
        ordering = ['-pinned', '-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        from core.utils import unique_slugify
        if not self.slug:
            self.slug = unique_slugify(Announcement, self.title, instance=self)
        super().save(*args, **kwargs)

    @property
    def is_visible_now(self):
        now = timezone.now()
        if self.start_at and now < self.start_at:
            return False
        if self.end_at and now > self.end_at:
            return False
        return True


# ============================================================
#  رویدادها
# ============================================================
class Event(TimeStampedModel, UserStampedModel, PublishableModel, SEOModel, ContentViewMixin):
    title = models.CharField(_('عنوان رویداد'), max_length=255)
    slug = models.SlugField(_('شناسه'), max_length=255, unique=True, allow_unicode=True)
    description = models.TextField(_('توضیح کوتاه'), blank=True)
    body = models.TextField(_('متن کامل'), blank=True)
    image = models.ForeignKey('media_library.MediaFile', verbose_name=_('تصویر'),
                              on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='event_images')
    start_at = models.DateTimeField(_('زمان شروع'), db_index=True)
    end_at = models.DateTimeField(_('زمان پایان'), null=True, blank=True)
    location = models.CharField(_('محل برگزاری'), max_length=255, blank=True)
    registration_url = models.URLField(_('لینک ثبت‌نام'), max_length=500, blank=True)

    class Meta:
        verbose_name = _('رویداد')
        verbose_name_plural = _('رویدادها')
        ordering = ['-start_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        from core.utils import unique_slugify
        if not self.slug:
            self.slug = unique_slugify(Event, self.title, instance=self)
        super().save(*args, **kwargs)


# ============================================================
#  جوایز (مطابق فرانت‌اند فعلی: rank / amount / special)
# ============================================================
class Award(TimeStampedModel, PublishableModel, ContentViewMixin, OrderedModel):
    rank_title = models.CharField(_('عنوان رتبه'), max_length=100,
                                  help_text=_('مثلاً: رتبه نخست'))
    amount_text = models.CharField(_('مبلغ / مقدار'), max_length=100,
                                   help_text=_('مثلاً: ۱۲ میلیارد ریال'))
    amount_value = models.DecimalField(_('مبلغ عددی (اختیاری)'), max_digits=18, decimal_places=2,
                                       null=True, blank=True)
    special = models.BooleanField(_('جایزه ویژه'), default=False,
                                  help_text=_('با پس‌زمینه رنگی نمایش داده می‌شود'))
    description = models.TextField(_('توضیحات'), blank=True)
    icon = models.CharField(_('آیکون'), max_length=64, blank=True)

    class Meta:
        verbose_name = _('جایزه')
        verbose_name_plural = _('جوایز')
        ordering = ['sort_order']

    def __str__(self):
        return f'{self.rank_title} — {self.amount_text}'


# ============================================================
#  اعضای هیئت داوران (مطابق فرانت‌اند: name / role / bio)
# ============================================================
class JuryMember(TimeStampedModel, PublishableModel, ContentViewMixin, OrderedModel):
    full_name = models.CharField(_('نام کامل'), max_length=150)
    role_title = models.CharField(_('سمت / تخصص'), max_length=255,
                                  help_text=_('مثلاً: معمار، پژوهشگر و استاد دانشگاه، ایران'))
    specialty = models.CharField(_('تخصص و حوزه فعالیت'), max_length=255, blank=True,
                                 help_text=_('مثلاً: حفاظت از بناهای تاریخی — خط جداگانه زیر نام در فرانت‌اند'))
    bio = models.TextField(_('بیوگرافی'), blank=True)
    photo = models.ForeignKey('media_library.MediaFile', verbose_name=_('تصویر داور'),
                              on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='jury_photos')
    country = models.CharField(_('کشور'), max_length=100, blank=True)

    class Meta:
        verbose_name = _('عضو هیئت داوران')
        verbose_name_plural = _('اعضای هیئت داوران')
        ordering = ['sort_order']

    def __str__(self):
        return self.full_name


# ============================================================
#  پرسش‌های متداول
# ============================================================
class FAQItem(TimeStampedModel, PublishableModel, ContentViewMixin, OrderedModel):
    question = models.CharField(_('پرسش'), max_length=500)
    answer = models.TextField(_('پاسخ'))
    category = models.CharField(_('دسته‌بندی'), max_length=100, blank=True)

    class Meta:
        verbose_name = _('پرسش متداول')
        verbose_name_plural = _('پرسش‌های متداول')
        ordering = ['sort_order']

    def __str__(self):
        return self.question[:80]


# ============================================================
#  گالری تصاویر
# ============================================================
class GalleryImage(TimeStampedModel, PublishableModel, ContentViewMixin, OrderedModel):
    title = models.CharField(_('عنوان'), max_length=255, blank=True)
    image = models.ForeignKey('media_library.MediaFile', verbose_name=_('تصویر'),
                              on_delete=models.CASCADE, related_name='gallery_images')
    alt_text = models.CharField(_('متن جایگزین'), max_length=255, blank=True)
    caption = models.TextField(_('توضیح کوتاه'), blank=True)
    album = models.CharField(_('آلبوم'), max_length=100, blank=True, db_index=True)

    class Meta:
        verbose_name = _('تصویر گالری')
        verbose_name_plural = _('گالری تصاویر')
        ordering = ['sort_order', '-created_at']

    def __str__(self):
        return self.title or f'تصویر #{self.pk}'


# ============================================================
#  فایل‌های راهنما (دریافت راهنما در سایت)
# ============================================================
class GuideFile(TimeStampedModel, PublishableModel, ContentViewMixin, OrderedModel):
    title = models.CharField(_('عنوان'), max_length=255)
    description = models.TextField(_('توضیحات'), blank=True)
    file = models.ForeignKey('media_library.MediaFile', verbose_name=_('فایل'),
                             on_delete=models.SET_NULL, null=True, blank=True,
                             related_name='guide_files')
    version = models.CharField(_('نسخه'), max_length=50, blank=True)
    download_count = models.PositiveIntegerField(_('تعداد دانلود'), default=0)

    class Meta:
        verbose_name = _('فایل راهنما')
        verbose_name_plural = _('فایل‌های راهنما')
        ordering = ['sort_order']

    def __str__(self):
        return self.title


# ============================================================
#  اطلاعات تماس
# ============================================================
class ContactInfo(TimeStampedModel, ContentViewMixin, OrderedModel):
    class ContactType(models.TextChoices):
        PHONE = 'phone', 'تلفن'
        MOBILE = 'mobile', 'موبایل'
        EMAIL = 'email', 'ایمیل'
        ADDRESS = 'address', 'آدرس'
        WEBSITE = 'website', 'وبسایت'
        TELEGRAM = 'telegram', 'تلگرام'
        INSTAGRAM = 'instagram', 'اینستاگرام'
        WHATSAPP = 'whatsapp', 'واتساپ'
        LINKEDIN = 'linkedin', 'لینکدین'
        OTHER = 'other', 'سایر'

    contact_type = models.CharField(_('نوع'), max_length=20, choices=ContactType.choices,
                                    default=ContactType.OTHER, db_index=True)
    label = models.CharField(_('عنوان'), max_length=100, blank=True)
    value = models.CharField(_('مقدار'), max_length=500)
    icon = models.CharField(_('آیکون'), max_length=64, blank=True)
    url = models.CharField(_('لینک (برای شبکه‌های اجتماعی)'), max_length=500, blank=True)

    class Meta:
        verbose_name = _('اطلاعات تماس')
        verbose_name_plural = _('اطلاعات تماس')
        ordering = ['sort_order']

    def __str__(self):
        return f'{self.get_contact_type_display()}: {self.value[:50]}'


# ============================================================
#  آمار و ارقام (مطابق فرانت‌اند: value / label / status)
# ============================================================
class Statistic(TimeStampedModel, PublishableModel, ContentViewMixin, OrderedModel):
    value = models.CharField(_('مقدار'), max_length=100,
                             help_text=_('مثلاً: ۲۴.۵ یا «رایگان»'))
    label = models.CharField(_('توضیح / برچسب'), max_length=255,
                             help_text=_('مثلاً: مجموع جوایز (میلیارد ریال)'))
    status_text = models.CharField(_('وضعیت نمایشی'), max_length=100, blank=True,
                                   help_text=_('مثلاً: «به پایان رسید» — قرمز نمایش داده می‌شود'))
    icon = models.CharField(_('آیکون'), max_length=64, blank=True)

    class Meta:
        verbose_name = _('آمار')
        verbose_name_plural = _('آمار و ارقام')
        ordering = ['sort_order']

    def __str__(self):
        return f'{self.value} — {self.label}'
