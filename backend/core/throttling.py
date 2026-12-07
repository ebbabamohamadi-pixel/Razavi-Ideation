"""Throttleهای نقش‌دار — محدودسازی نرخ درخواست
در حالت تست (DJANGO_TESTING=true) همه throttleها bypass می‌شوند.
"""
import os

from django.conf import settings
from rest_framework.throttling import ScopedRateThrottle


def _testing_mode():
    return getattr(settings, 'TESTING_MODE', False) or \
        os.environ.get('DJANGO_TESTING', '').lower() in ('1', 'true', 'yes')


class BypassableThrottle(ScopedRateThrottle):
    """در حالت تست محدودسازی نرخ غیرفعال است"""

    def allow_request(self, request, view):
        if _testing_mode():
            return True
        return super().allow_request(request, view)


class AuthThrottle(BypassableThrottle):
    """ورود / بازیابی رمز — سخت‌گیرانه"""
    scope = 'auth'


class FormSubmitThrottle(BypassableThrottle):
    """ارسال فرم‌های عمومی"""
    scope = 'form_submit'


class PublicReadThrottle(BypassableThrottle):
    """APIهای عمومی سایت"""
    scope = 'public_read'
