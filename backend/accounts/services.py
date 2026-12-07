"""سرویس‌های احراز هویت: محدودیت تلاش ورود، مدیریت توکن‌ها"""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken


def is_login_locked(username, ip_address=None):
    """
    بررسی قفل بودن حساب به دلیل تلاش‌های ناموفق زیاد.
    بازگشتی: (locked: bool, remaining_seconds: int, attempts: int)
    """
    from accounts.models import LoginAttempt
    window_start = timezone.now() - timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
    failed = LoginAttempt.objects.filter(
        username__iexact=username,
        successful=False,
        created_at__gte=window_start,
    ).count()
    max_attempts = settings.LOGIN_MAX_FAILED_ATTEMPTS
    if failed >= max_attempts:
        newest = LoginAttempt.objects.filter(
            username__iexact=username, successful=False,
        ).order_by('-created_at').first()
        if newest:
            unlock_at = newest.created_at + timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
            remaining = max(0, int((unlock_at - timezone.now()).total_seconds()))
        else:
            remaining = settings.LOGIN_LOCKOUT_MINUTES * 60
        return True, remaining, failed
    return False, 0, failed


def record_login_attempt(username, ip_address=None, user_agent='', successful=False):
    from accounts.models import LoginAttempt
    LoginAttempt.objects.create(
        username=username[:150], ip_address=ip_address,
        user_agent=user_agent[:500], successful=successful,
    )


def cleanup_old_attempts(days=30):
    """پاکسازی تلاش‌های قدیمی (برای جلوگیری از رشد جدول)"""
    from accounts.models import LoginAttempt
    cutoff = timezone.now() - timedelta(days=days)
    deleted, _ = LoginAttempt.objects.filter(created_at__lt=cutoff).delete()
    return deleted


def blacklist_all_user_tokens(user):
    """خروج از همه نشست‌ها — بلاک‌لیست کردن همه refresh tokenهای کاربر"""
    tokens = OutstandingToken.objects.filter(user=user)
    for token in tokens:
        BlacklistedToken.objects.get_or_create(token=token)
    return tokens.count()
