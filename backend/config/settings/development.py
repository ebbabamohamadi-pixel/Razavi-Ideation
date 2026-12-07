"""پیکربندی محیط Development"""
from .base import *  # noqa: F401,F403

DEBUG = env_bool('DJANGO_DEBUG', True)

ALLOWED_HOSTS = ['*'] if DEBUG else ALLOWED_HOSTS

# در dev ایمیل در کنسول چاپ می‌شود
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# سرو فایل‌های media در حالت توسعه
STATICFILES_DIRS = []

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {'format': '[{asctime}] {levelname} {name} — {message}', 'style': '{'},
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'verbose'},
    },
    'root': {'handlers': ['console'], 'level': 'INFO'},
}
