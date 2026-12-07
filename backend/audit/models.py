"""مدل تاریخچه تغییرات — معادل «تاریخچه تغییرات» پنل فرانت‌اند"""
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import TimeStampedModel


class ActivityLog(TimeStampedModel):
    """ثبت فعالیت‌ها: ورود/خروج، ایجاد، ویرایش، حذف، انتشار، تغییر وضعیت، آپلود رسانه و ..."""

    class Action(models.TextChoices):
        LOGIN = 'login', 'ورود به پنل'
        LOGOUT = 'logout', 'خروج از حساب'
        CREATE = 'create', 'ایجاد'
        UPDATE = 'update', 'ویرایش'
        DELETE = 'delete', 'حذف'
        PUBLISH = 'publish', 'انتشار'
        UNPUBLISH = 'unpublish', 'لغو انتشار'
        DUPLICATE = 'duplicate', 'تکثیر'
        REORDER = 'reorder', 'تغییر ترتیب'
        STATUS_CHANGE = 'status_change', 'تغییر وضعیت'
        PASSWORD_CHANGE = 'password_change', 'تغییر رمز عبور'
        PASSWORD_RESET = 'password_reset', 'بازیابی رمز عبور'
        MEDIA_UPLOAD = 'media_upload', 'بارگذاری رسانه'
        MEDIA_DELETE = 'media_delete', 'حذف رسانه'
        SETTINGS_UPDATE = 'settings_update', 'بروزرسانی تنظیمات'
        EXPORT = 'export', 'خروجی داده‌ها'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_('کاربر'),
                             on_delete=models.SET_NULL, null=True, blank=True,
                             related_name='activity_logs')
    username_snapshot = models.CharField(_('نام کاربری'), max_length=150, blank=True)
    action = models.CharField(_('عملیات'), max_length=30, choices=Action.choices, db_index=True)
    model_name = models.CharField(_('مدل'), max_length=100, blank=True)
    object_id = models.CharField(_('شناسه شیء'), max_length=100, blank=True)
    object_repr = models.CharField(_('نمایش شیء'), max_length=255, blank=True)
    changes = models.JSONField(_('جزئیات تغییرات'), default=dict, blank=True)
    ip_address = models.GenericIPAddressField(_('IP'), null=True, blank=True)
    user_agent = models.CharField(_('مرورگر'), max_length=500, blank=True)

    class Meta:
        verbose_name = _('گزارش فعالیت')
        verbose_name_plural = _('تاریخچه تغییرات')
        ordering = ['-created_at']
        indexes = [models.Index(fields=['action', 'created_at'])]

    def __str__(self):
        return f'{self.get_action_display()} — {self.username_snapshot or "ناشناس"} — {self.object_repr[:50]}'

    @property
    def user_display(self):
        """نمایش کاربر — مطابق فرانت‌اند (مثلاً: مدیر کل)"""
        if self.user:
            return str(self.user)
        return self.username_snapshot or 'سیستم'
