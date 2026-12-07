"""اعتبارسنج‌های سفارشی"""
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from core.utils import is_valid_hex_color

IR_MOBILE_RE = r'^09\d{9}$'


def validate_hex_color(value):
    if not is_valid_hex_color(value):
        raise ValidationError(_('رنگ باید به فرمت HEX باشد؛ مثلاً: #087F78'))


def validate_iranian_mobile(value):
    import re
    digits = re.sub(r'[\s\-\(\)]', '', str(value))
    if not re.match(IR_MOBILE_RE, digits):
        raise ValidationError(_('شماره موبایل باید به شکل 09xxxxxxxxx باشد.'))
    return digits


def validate_national_id(value):
    """
    اعتبارسنجی کد ملی ایران با الگوریتم چک‌سام کنترلی
    """
    value = str(value).strip()
    if not value.isdigit() or len(value) != 10:
        raise ValidationError(_('کد ملی باید ۱۰ رقم باشد.'))

    if value == value[0] * 10:
        raise ValidationError(_('کد ملی نامعتبر است.'))

    check = int(value[9])
    total = sum(int(value[i]) * (10 - i) for i in range(9)) % 11
    if not (total < 2 and check == total) and not (total >= 2 and check == 11 - total):
        raise ValidationError(_('کد ملی نامعتبر است.'))


def validate_economic_code(value):
    """
    شناسه ملی اشخاص حقوقی (۱۱ رقم) یا شناسه اقتصادی (۱۲ رقم)
    """
    value = str(value).strip()
    if not value.isdigit() or len(value) not in (11, 12):
        raise ValidationError(_('شناسه ملی حقوقی باید ۱۱ رقم و شناسه اقتصادی باید ۱۲ رقم باشد.'))


def validate_positive_duration(value):
    if int(value) < 1000:
        raise ValidationError(_('مدت نمایش باید حداقل ۱۰۰۰ میلی‌ثانیه باشد.'))
