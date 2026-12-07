"""مدل‌های منوها — ساختار درختی با زیرمنو"""
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import OrderedModel, TimeStampedModel


class Menu(TimeStampedModel):
    """منو — منوی عمودی ثابت سایت با کد main مدیریت می‌شود"""
    name = models.CharField(_('نام منو'), max_length=100)
    code = models.SlugField(_('کد یکتا'), max_length=60, unique=True,
                            help_text=_('مثلاً main — فرانت‌اند با این کد منو را می‌گیرد'))
    description = models.TextField(_('توضیحات'), blank=True)
    is_active = models.BooleanField(_('فعال'), default=True)

    class Meta:
        verbose_name = _('منو')
        verbose_name_plural = _('منوها')
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.code})'


class MenuItem(TimeStampedModel, OrderedModel):
    """آیتم منو — با پشتیبانی زیرمنو، آیکون، مقصد داخلی (صفحه/لنگر) و URL خارجی"""
    menu = models.ForeignKey(Menu, verbose_name=_('منو'), on_delete=models.CASCADE,
                             related_name='items')
    parent = models.ForeignKey('self', verbose_name=_('زیرمنو از'), on_delete=models.CASCADE,
                               null=True, blank=True, related_name='children')
    title = models.CharField(_('عنوان'), max_length=150)
    icon = models.CharField(_('آیکون (ایموجی)'), max_length=16, blank=True,
                            help_text=_('ایموجی نمایش داده شده در منو؛ مثلاً 🏠'))
    # مقصدها: یکی از این سه
    page = models.ForeignKey('cms.Page', verbose_name=_('صفحه داخلی'), on_delete=models.SET_NULL,
                             null=True, blank=True, related_name='menu_items',
                             help_text=_('لینک به یک صفحه از CMS'))
    anchor = models.SlugField(_('شناسه لنگر (Anchor)'), max_length=120, blank=True, allow_unicode=True,
                              help_text=_('شناسه سکشن مقصد در صفحه — مثل: prizes'))
    url = models.CharField(_('URL خارجی'), max_length=500, blank=True,
                           help_text=_('در صورت لینک خارجی — مقصد داخلی را نادیده می‌گیرد'))
    open_in_new_tab = models.BooleanField(_('باز شدن در تب جدید'), default=False)
    is_active = models.BooleanField(_('فعال'), default=True, db_index=True)

    class Meta:
        verbose_name = _('آیتم منو')
        verbose_name_plural = _('آیتم‌های منو')
        ordering = ['sort_order']

    def __str__(self):
        return f'{self.menu.name}: {self.title}'

    @property
    def href(self):
        """آدرس نهایی آیتم بر اساس نوع مقصد"""
        if self.url:
            return self.url
        if self.page:
            return f'/{self.page.slug}/' + (f'#{self.anchor}' if self.anchor else '')
        if self.anchor:
            return f'#{self.anchor}'
        return '#'
