"""
پیکربندی Production — با Gunicorn + PostgreSQL + (اختیاری) Redis

اجرا:
    DJANGO_SETTINGS_MODULE=config.settings.production gunicorn config.wsgi:application
"""
import sys

from django.core.exceptions import ImproperlyConfigured

from . import base as base_settings
from .base import *  # noqa: F401,F403

DEBUG = False

# ---------- الزامات امنیتی ----------
if SECRET_KEY.startswith('dev-insecure') or 'change-me' in SECRET_KEY:
    raise ImproperlyConfigured(
        'DJANGO_SECRET_KEY باید در production مقدار امن و یکتا داشته باشد.'
    )

# نام‌های دارای زیرخط با import * وارد نمی‌شوند؛ از ماژول پایه ارجاع می‌دهیم.
if not base_settings._db:
    raise ImproperlyConfigured(
        'در production استفاده از PostgreSQL الزامی است. '
        'متغیر DATABASE_URL یا POSTGRES_* را در .env تنظیم کنید.'
    )

ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS')
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured('DJANGO_ALLOWED_HOSTS در production نباید خالی باشد.')

CSRF_TRUSTED_ORIGINS = env_list('CSRF_TRUSTED_ORIGINS')

USE_X_FORWARDED_HOST = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

SECURE_SSL_REDIRECT = env_bool('SECURE_SSL_REDIRECT', True)
SECURE_HSTS_SECONDS = env_int('SECURE_HSTS_SECONDS', 31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

EMAIL_BACKEND = env_str('EMAIL_BACKEND', 'django.core.mail.backends.smtp.EmailBackend')
