"""مدل‌های فرم‌ها: تعریف فرم، درخواست‌های ثبت‌نام، پیام‌های تماس"""
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import TimeStampedModel


class FormDefinition(TimeStampedModel):
    """تعریف فرم‌های سایت (ثبت‌نام فردی / گروهی / حقوقی / تماس و ...)"""

    class FormType(models.TextChoices):
        INDIVIDUAL = 'individual', 'ثبت‌نام فردی'
        GROUP = 'group', 'ثبت‌نام گروهی'
        LEGAL = 'legal', 'ثبت‌نام حقوقی'
        CONTACT = 'contact', 'تماس با ما'
        OTHER = 'other', 'سایر'

    name = models.CharField(_('نام فرم'), max_length=150)
    code = models.SlugField(_('کد یکتا'), max_length=60, unique=True,
                            help_text=_('مثلاً individual / group / legal'))
    form_type = models.CharField(_('نوع'), max_length=20, choices=FormType.choices,
                                 default=FormType.OTHER)
    description = models.TextField(_('توضیحات فرم'), blank=True)
    is_active = models.BooleanField(_('فعال (دریافت درخواست)'), default=True)
    success_message = models.TextField(_('پیام موفقیت'), blank=True,
                                       default='درخواست شما با موفقیت ثبت شد.')

    class Meta:
        verbose_name = _('تعریف فرم')
        verbose_name_plural = _('تعریف فرم‌ها')
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.code})'


class FormSubmission(TimeStampedModel):
    """درخواست ثبت‌نام — داده‌های ساختاریافته در JSON با شماره پیگیری یکتا"""

    class Status(models.TextChoices):
        NEW = 'new', 'جدید'
        IN_REVIEW = 'in_review', 'در حال بررسی'
        NEEDS_INFO = 'needs_info', 'نیاز به اطلاعات بیشتر'
        APPROVED = 'approved', 'تأیید شده'
        REJECTED = 'rejected', 'رد شده'
        ARCHIVED = 'archived', 'بایگانی'

    form = models.ForeignKey(FormDefinition, verbose_name=_('فرم'), on_delete=models.PROTECT,
                             related_name='submissions')
    tracking_code = models.CharField(_('شماره پیگیری'), max_length=40, unique=True, db_index=True)
    status = models.CharField(_('وضعیت'), max_length=20, choices=Status.choices,
                              default=Status.NEW, db_index=True)
    data = models.JSONField(_('داده‌های فرم'), default=dict)
    ip_address = models.GenericIPAddressField(_('IP ارسال‌کننده'), null=True, blank=True)
    user_agent = models.CharField(_('مرورگر'), max_length=500, blank=True)
    admin_note = models.TextField(_('یادداشت مدیریت'), blank=True)
    reviewed_by = models.ForeignKey('accounts.User', verbose_name=_('بررسیکننده'),
                                    on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='reviewed_submissions')
    reviewed_at = models.DateTimeField(_('زمان بررسی'), null=True, blank=True)

    class Meta:
        verbose_name = _('درخواست ثبت‌نام')
        verbose_name_plural = _('درخواست‌های ثبت‌نام')
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status', 'created_at'])]

    def __str__(self):
        return f'{self.tracking_code} — {self.get_status_display()}'


class ContactMessage(TimeStampedModel):
    """پیام‌های فرم تماس با ما"""
    name = models.CharField(_('نام و نام خانوادگی'), max_length=150)
    email = models.EmailField(_('ایمیل'))
    phone = models.CharField(_('تلفن'), max_length=20, blank=True)
    subject = models.CharField(_('موضوع'), max_length=255)
    message = models.TextField(_('متن پیام'))
    is_read = models.BooleanField(_('خوانده شده'), default=False, db_index=True)
    ip_address = models.GenericIPAddressField(_('IP'), null=True, blank=True)

    class Meta:
        verbose_name = _('پیام تماس')
        verbose_name_plural = _('پیام‌های تماس')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.subject} — {self.name}'
