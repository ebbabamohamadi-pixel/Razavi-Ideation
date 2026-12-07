"""ابزارهای مشترک"""
import re
import uuid

from django.db import models
from django.utils.text import slugify


def unique_slugify(model_or_queryset, value, instance=None, slug_field='slug', max_length=255):
    """
    تولید slug یکتا از value — با در نظر نگرفتن خود instance در حال ویرایش.
    ورودی می‌تواند مدل یا queryset باشد. فارسی پشتیبانی می‌شود (allow_unicode).
    """
    if hasattr(model_or_queryset, 'objects'):
        queryset = model_or_queryset.objects.all()
    else:
        queryset = model_or_queryset
    base = slugify(value, allow_unicode=True)[:max_length - 13].strip('-') or uuid.uuid4().hex[:8]
    slug = base
    if instance and instance.pk:
        queryset = queryset.exclude(pk=instance.pk)

    counter = 2
    while queryset.filter(**{f'{slug_field}__iexact': slug}).exists():
        suffix = f'-{counter}'
        slug = f'{base[:max_length - len(suffix)]}{suffix}'
        counter += 1
    return slug


def get_client_ip(request):
    """استخراج IP واقعی کاربر با در نظر گرفتن reverse proxy"""
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR') or ''


def get_client_user_agent(request):
    return (request.META.get('HTTP_USER_AGENT') or '')[:500]


TRACKING_CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'  # بدون حروف مبهم


def generate_tracking_code(prefix='REG', length=8):
    """شماره پیگیری یکتا و خوانا: REG-8K3MZ9QP-XXXXXX"""
    import secrets
    code = ''.join(secrets.choice(TRACKING_CODE_ALPHABET) for _ in range(length))
    return f'{prefix}-{code}-{uuid.uuid4().hex[:6].upper()}'


HEX_COLOR_RE = re.compile(r'^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$')


def is_valid_hex_color(value):
    return bool(value) and bool(HEX_COLOR_RE.match(str(value)))


def build_absolute_file_url(request, file_field):
    """آدرس مطلق فایل برای پاسخ API"""
    if not file_field:
        return None
    try:
        url = file_field.url
    except (ValueError, AttributeError):
        return None
    if request is not None:
        return request.build_absolute_uri(url)
    return url


def find_max_order(model, filter_kwargs=None):
    """بزرگ‌ترین sort_order در queryset + ۱"""
    qs = model.objects.all()
    if filter_kwargs:
        qs = qs.filter(**filter_kwargs)
    return (qs.aggregate(models.Max('sort_order'))['sort_order__max'] or 0) + 1
