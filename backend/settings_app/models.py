"""تنظیمات عمومی سایت — مدل Singleton (فقط یک رکورد)"""
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import TimeStampedModel
from core.validators import validate_hex_color


class SiteSetting(TimeStampedModel):
    """
    تنظیمات عمومی سایت — همه بخش‌های ظاهری و عمومی سایت از اینجا کنترل می‌شوند:
    نام سایت، لوگو، رنگ‌بندی، فوتر، CTA، تماس و سیاست آپلود
    """
    # اطلاعات عمومی
    site_name = models.CharField(_('نام سایت'), max_length=255,
                                 default='مسابقه بین‌المللی طراحی منظر گلزار شهدای میناب')
    tagline = models.CharField(_('شعار سایت'), max_length=255, blank=True,
                               default='میناب؛ علیه فراموشی')
    logo = models.ForeignKey('media_library.MediaFile', verbose_name=_('لوگو'),
                             on_delete=models.SET_NULL, null=True, blank=True,
                             related_name='site_logos')
    favicon = models.ForeignKey('media_library.MediaFile', verbose_name=_('فاویکون'),
                                on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='site_favicons')

    # تماس
    phone = models.CharField(_('شماره تماس'), max_length=50, blank=True)
    email = models.EmailField(_('ایمیل'), blank=True)
    address = models.TextField(_('آدرس'), blank=True)

    # ظاهر
    primary_color = models.CharField(_('رنگ اصلی'), max_length=9, default='#087F78',
                                     validators=[validate_hex_color])
    secondary_color = models.CharField(_('رنگ فرعی'), max_length=9, default='#b45309',
                                       validators=[validate_hex_color])
    font_family = models.CharField(_('فونت'), max_length=100, default='Vazirmatn')

    # فوتر
    footer_org = models.CharField(_('نام سازمان در فوتر'), max_length=255, blank=True,
                                  default='آستان قدس رضوی')
    footer_co = models.TextField(_('متن همکاری در فوتر'), blank=True,
                                 default='برگزارکننده مسابقه با همکاری استانداری هرمزگان و شهرداری میناب')
    footer_copy = models.CharField(_('متن کپی‌رایت'), max_length=255, blank=True,
                                   default='© ۱۴۰۵ - تمامی حقوق محفوظ است.')

    # بخش CTA (فراخوان اقدام)
    cta_title = models.CharField(_('عنوان CTA'), max_length=255, blank=True, default='دعوت به طراحی')
    cta_text = models.TextField(_('متن CTA'), blank=True,
                                default='از معماران، معماران منظر، شهرسازان و عموم طراحان در سراسر جهان دعوت می‌شود تا منظر و فضایی یادمانی بیافرینند.')
    cta_btn_text = models.CharField(_('متن دکمه CTA'), max_length=100, blank=True, default='ثبت‌نام کنید ←')
    cta_btn_link = models.CharField(_('لینک دکمه CTA'), max_length=500, blank=True, default='#register')

    # شبکه‌های اجتماعی: {"instagram": "...", "telegram": "..."}
    social_links = models.JSONField(_('شبکه‌های اجتماعی'), default=dict, blank=True)

    # سیاست آپلود (قابل تنظیم از پنل)
    allowed_upload_extensions = models.JSONField(
        _('فرمت‌های مجاز آپلود'), null=True, blank=True,
        help_text='مثلاً: {"image": ["jpg","png","webp"], "document": ["pdf"]}'
                  ' — در صورت خالی بودن، پیش‌فرض سیستم استفاده می‌شود')
    max_upload_size_mb = models.PositiveIntegerField(_('حداکثر حجم آپلود (مگابایت)'), default=10)

    maintenance_mode = models.BooleanField(_('حالت تعمیرات'), default=False)

    # تنظیمات دلخواه اضافی
    extra_settings = models.JSONField(_('تنظیمات اضافی'), default=dict, blank=True)

    class Meta:
        verbose_name = _('تنظیمات سایت')
        verbose_name_plural = _('تنظیمات سایت')

    def __str__(self):
        return f'تنظیمات سایت: {self.site_name}'

    @classmethod
    def get_solo(cls):
        """دریافت رکورد یکتای تنظیمات — در صورت نبود، ساخته می‌شود"""
        obj = cls.objects.first()
        if not obj:
            obj = cls.objects.create()
        return obj
