"""مدل‌های کاربران و احراز هویت — Custom User Model از ابتدای پروژه"""
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

from core import roles


class User(AbstractUser):
    """
    کاربر سفارشی با نقش پنل مدیریت.
    مجوزها هم از طریق Django Groups (ماتریس دسترسی) و هم در سطح API اعمال می‌شوند.
    """

    class Role(models.TextChoices):
        SUPER_ADMIN = roles.SUPER_ADMIN, roles.ROLE_LABELS[roles.SUPER_ADMIN]
        ADMIN = roles.ADMIN, roles.ROLE_LABELS[roles.ADMIN]
        CONTENT_MANAGER = roles.CONTENT_MANAGER, roles.ROLE_LABELS[roles.CONTENT_MANAGER]
        MEDIA_MANAGER = roles.MEDIA_MANAGER, roles.ROLE_LABELS[roles.MEDIA_MANAGER]
        EDITOR = roles.EDITOR, roles.ROLE_LABELS[roles.EDITOR]

    role = models.CharField(_('نقش'), max_length=30, choices=Role.choices, default=Role.EDITOR,
                            db_index=True)
    phone = models.CharField(_('شماره تماس'), max_length=20, blank=True)
    avatar = models.ForeignKey(
        'media_library.MediaFile', verbose_name=_('آواتار'),
        on_delete=models.SET_NULL, null=True, blank=True, related_name='user_avatars',
    )
    last_login_ip = models.GenericIPAddressField(_('آخرین IP ورود'), null=True, blank=True)

    class Meta:
        verbose_name = _('کاربر')
        verbose_name_plural = _('کاربران')
        ordering = ['-date_joined']

    def __str__(self):
        return f'{self.get_full_name() or self.username} ({self.get_role_display()})'

    @property
    def is_super_admin(self):
        return self.is_superuser or self.role == self.Role.SUPER_ADMIN

    def save(self, *args, **kwargs):
        # مدیر ارشد سیستم همیشه نقش super_admin دارد
        if self.is_superuser and not self.role == self.Role.SUPER_ADMIN:
            self.role = self.Role.SUPER_ADMIN
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new:
            self.sync_role_group()

    def sync_role_group(self):
        """همگام‌سازی عضویت گروه‌های دسترسی با نقش کاربر"""
        from django.contrib.auth.models import Group
        try:
            group, _ = Group.objects.get_or_create(name=f'role:{self.role}')
        except Exception:
            return  # قبل از اجرای مایگریشن‌ها / seed
        self.groups.clear()
        self.groups.add(group)


class LoginAttempt(models.Model):
    """ثبت تلاش‌های ورود — برای محدودسازی تلاش‌های ناموفق"""
    username = models.CharField(_('نام کاربری'), max_length=150, db_index=True)
    ip_address = models.GenericIPAddressField(_('آدرس IP'), null=True, blank=True, db_index=True)
    successful = models.BooleanField(_('موفق'), default=False, db_index=True)
    user_agent = models.CharField(_('مرورگر'), max_length=500, blank=True)
    created_at = models.DateTimeField(_('زمان'), auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = _('تلاش ورود')
        verbose_name_plural = _('تلاش‌های ورود')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.username} — {"موفق" if self.successful else "ناموفق"} — {self.created_at}'
