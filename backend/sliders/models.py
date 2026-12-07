"""مدل‌های اسلایدشو"""
from django.core.validators import URLValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import OrderedModel, TimeStampedModel
from core.validators import validate_positive_duration


class SliderGroup(TimeStampedModel, OrderedModel):
    """گروه اسلایدشو — سایت فعلی گروه hero دارد؛ قابل توسعه برای اسلایدشوهای دیگر"""
    name = models.CharField(_('نام گروه'), max_length=100)
    code = models.SlugField(_('کد یکتا'), max_length=60, unique=True,
                            help_text=_('مثلاً hero'))
    description = models.TextField(_('توضیحات'), blank=True)
    is_active = models.BooleanField(_('فعال'), default=True)

    class Meta:
        verbose_name = _('گروه اسلایدشو')
        verbose_name_plural = _('گروه‌های اسلایدشو')
        ordering = ['sort_order']

    def __str__(self):
        return f'{self.name} ({self.code})'


class Slide(TimeStampedModel, OrderedModel):
    """اسلاید — همه فیلدهای موردنیاز فرانت‌اند فعلی و قابل توسعه"""
    group = models.ForeignKey(SliderGroup, verbose_name=_('گروه'), on_delete=models.CASCADE,
                              related_name='slides')

    badge = models.CharField(_('نشان (Badge)'), max_length=255, blank=True,
                             help_text=_('متن بالای عنوان، مثلاً: آزاد برای طراحان، معماران و شهرسازان'))
    title = models.TextField(_('عنوان اصلی'), blank=True,
                             help_text=_('میتواند شامل <br> باشد'))
    subtitle = models.TextField(_('توضیحات / زیرعنوان'), blank=True)
    description = models.TextField(_('توضیحات تکمیلی'), blank=True)

    # رسانه‌ها از کتابخانه مرکزی — یا آدرس خارجی
    image_desktop = models.ForeignKey('media_library.MediaFile', verbose_name=_('تصویر دسکتاپ'),
                                      on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='slide_desktop_images')
    image_mobile = models.ForeignKey('media_library.MediaFile', verbose_name=_('تصویر موبایل'),
                                     on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='slide_mobile_images')
    video = models.ForeignKey('media_library.MediaFile', verbose_name=_('ویدئو'),
                              on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='slide_videos')
    cover_image = models.ForeignKey('media_library.MediaFile', verbose_name=_('تصویر کاور'),
                                    on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='slide_cover_images')
    external_image_url = models.URLField(_('آدرس تصویر خارجی'), max_length=500, blank=True,
                                         validators=[URLValidator()],
                                         help_text=_('در صورت عدم انتخاب از کتابخانه رسانه'))

    # دکمه اول و دوم (فرمت استاندارد) + دکمه‌های بیشتر در JSON
    button1_text = models.CharField(_('متن دکمه اول'), max_length=100, blank=True)
    button1_link = models.CharField(_('لینک دکمه اول'), max_length=500, blank=True)
    button1_style = models.CharField(_('سبک دکمه اول'), max_length=20, default='primary',
                                     choices=[('primary', 'اصلی'), ('outline', 'خط‌دار')])
    button2_text = models.CharField(_('متن دکمه دوم'), max_length=100, blank=True)
    button2_link = models.CharField(_('لینک دکمه دوم'), max_length=500, blank=True)
    button2_style = models.CharField(_('سبک دکمه دوم'), max_length=20, default='outline',
                                     choices=[('primary', 'اصلی'), ('outline', 'خط‌دار')])
    extra_buttons = models.JSONField(_('دکمه‌های اضافی'), default=list, blank=True,
                                     help_text='[{"text": "...", "link": "#...", "type": "primary"}]')

    transition_type = models.CharField(_('نوع Transition'), max_length=20, default='fade',
                                       choices=[('fade', 'محو'), ('slide', 'لغزش'), ('zoom', 'بزرگ‌نمایی')])
    display_duration = models.PositiveIntegerField(
        _('مدت نمایش (میلی‌ثانیه)'), default=6000, validators=[validate_positive_duration])
    is_active = models.BooleanField(_('فعال (منتشر شده)'), default=True, db_index=True)

    class Meta:
        verbose_name = _('اسلاید')
        verbose_name_plural = _('اسلایدها')
        ordering = ['sort_order']

    def __str__(self):
        return f'اسلاید {self.sort_order} — {(self.title or self.badge)[:50]}'
