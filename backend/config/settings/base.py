"""
پیکربندی پایه پروژه — مشترک بین development و production
مقادیر از متغیرهای محیطی (فایل .env) خوانده می‌شوند.
"""
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv
import os

# BASE_DIR = backend/
BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / '.env')


# ---------- Environment helpers ----------
def env_str(key, default=''):
    return os.environ.get(key, default)


def env_bool(key, default=False):
    val = os.environ.get(key, str(default)).strip().lower()
    return val in ('1', 'true', 'yes', 'on')


def env_int(key, default=0):
    try:
        return int(os.environ.get(key, default))
    except (TypeError, ValueError):
        return default


def env_list(key, default=''):
    return [item.strip() for item in os.environ.get(key, default).split(',') if item.strip()]


# ---------- Core ----------
SECRET_KEY = env_str('DJANGO_SECRET_KEY', 'dev-insecure-secret-key-change-in-production')
ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1')

INSTALLED_APPS = [
    # Django
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third-party
    'corsheaders',
    'django_filters',
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'drf_spectacular',
    # Local apps
    'core',
    'accounts',
    'media_library',
    'cms',
    'sliders',
    'navigation',
    'content',
    'forms',
    'settings_app',
    'audit',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

# ---------- Database ----------
# PostgreSQL از طریق DATABASE_URL یا متغیرهای POSTGRES_* .
# اگر هیچ‌کدام تنظیم نشده باشند (فقط در development)، از SQLite استفاده می‌شود.
DATABASE_URL = env_str('DATABASE_URL')
POSTGRES_CREDENTIALS = {
    'NAME': env_str('POSTGRES_DB'),
    'USER': env_str('POSTGRES_USER'),
    'PASSWORD': env_str('POSTGRES_PASSWORD'),
    'HOST': env_str('POSTGRES_HOST', 'localhost'),
    'PORT': env_str('POSTGRES_PORT', '5432'),
}


def _parse_database_url(url):
    """پارسر سبک برای postgres://user:pass@host:port/dbname"""
    from urllib.parse import urlparse, unquote
    parsed = urlparse(url)
    return {
        'NAME': unquote(parsed.path.lstrip('/')),
        'USER': unquote(parsed.username or ''),
        'PASSWORD': unquote(parsed.password or ''),
        'HOST': parsed.hostname or 'localhost',
        'PORT': str(parsed.port or 5432),
    }


if DATABASE_URL:
    _db = _parse_database_url(DATABASE_URL)
elif POSTGRES_CREDENTIALS['NAME'] and POSTGRES_CREDENTIALS['USER']:
    _db = POSTGRES_CREDENTIALS
else:
    _db = None  # fallback: SQLite

if _db:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': _db['NAME'],
            'USER': _db['USER'],
            'PASSWORD': _db['PASSWORD'],
            'HOST': _db['HOST'],
            'PORT': _db['PORT'],
            'CONN_MAX_AGE': 60,
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# ---------- Cache (Redis در صورت نیاز، در غیر این صورت حافظه محلی) ----------
REDIS_URL = env_str('REDIS_URL')
if REDIS_URL:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': REDIS_URL,
            'KEY_PREFIX': 'minab_cms',
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'minab-cms-cache',
        }
    }

# ---------- Auth / User Model ----------
AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ---------- DRF ----------
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',  # برای Django admin / browsable API
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_PAGINATION_CLASS': 'core.pagination.StandardPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'EXCEPTION_HANDLER': 'core.exceptions.api_exception_handler',
    'DEFAULT_THROTTLE_RATES': {
        'auth': '15/min',          # ورود / بازیابی رمز
        'form_submit': '30/hour',  # ارسال فرم‌های عمومی
        'public_read': '300/min',  # APIهای عمومی سایت
    },
}

# ---------- Simple JWT ----------
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=env_int('ACCESS_TOKEN_MINUTES', 60)),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=env_int('REFRESH_TOKEN_DAYS', 7)),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
}

# ---------- API Docs (drf-spectacular) ----------
SPECTACULAR_SETTINGS = {
    'TITLE': 'Minab Memorial CMS API',
    'DESCRIPTION': 'بک‌اند Headless CMS مسابقه بین‌المللی طراحی منظر گلزار شهدای میناب — '
                   'تمام بخش‌های سایت از طریق این APIها مدیریت و ارائه می‌شوند.',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'COMPONENT_SPLIT_REQUEST': True,
    'SCHEMA_PATH_PREFIX': '/api/v1/',
    'SWAGGER_UI_SETTINGS': {'persistAuthorization': True},
}

# ---------- CORS / CSRF ----------
CORS_ALLOWED_ORIGINS = env_list('CORS_ALLOWED_ORIGINS', 'http://localhost:8000,http://127.0.0.1:5500')
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = env_list('CSRF_TRUSTED_ORIGINS', 'http://localhost:8000')

# ---------- i18n ----------
LANGUAGE_CODE = 'fa'
TIME_ZONE = 'Asia/Tehran'
USE_I18N = True
USE_TZ = True

# ---------- Static / Media ----------
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

MAX_UPLOAD_SIZE_MB = env_int('MAX_UPLOAD_SIZE_MB', 10)
FILE_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_SIZE_MB * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_SIZE_MB * 1024 * 1024

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ---------- Email ----------
EMAIL_BACKEND = env_str('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = env_str('EMAIL_HOST')
EMAIL_PORT = env_int('EMAIL_PORT', 587)
EMAIL_HOST_USER = env_str('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = env_str('EMAIL_HOST_PASSWORD')
EMAIL_USE_TLS = env_bool('EMAIL_USE_TLS', True)
DEFAULT_FROM_EMAIL = env_str('DEFAULT_FROM_EMAIL', 'noreply@minabmemorial.ir')

# ---------- Project-specific ----------
# پرچم حالت تست (برای غیرفعال شدن throttleها در manage.py test)
TESTING_MODE = env_bool('DJANGO_TESTING', False)

# در حالت تست، throttle پیش‌فرض DRF هم غیرفعال می‌شود
if TESTING_MODE:
    REST_FRAMEWORK = {**REST_FRAMEWORK, 'DEFAULT_THROTTLE_CLASSES': []}

# محدودیت تلاش‌های ناموفق ورود
LOGIN_MAX_FAILED_ATTEMPTS = env_int('LOGIN_MAX_FAILED_ATTEMPTS', 5)
LOGIN_LOCKOUT_MINUTES = env_int('LOGIN_LOCKOUT_MINUTES', 15)

# فرمت‌های مجاز آپلود (قابل تنظیم از پنل مدیریت از طریق تنظیمات سایت)
MEDIA_ALLOWED_EXTENSIONS = {
    'image': ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp'],
    'video': ['mp4', 'webm', 'mov', 'm4v'],
    'document': ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt'],
    'archive': ['zip', 'rar', '7z'],
}
# این پسوندها در هر شرایطی مسدودند (خطر اجرای اسکریپت / XSS)
MEDIA_ALWAYS_BLOCKED_EXTENSIONS = [
    'exe', 'dll', 'bat', 'cmd', 'com', 'scr', 'msi', 'jar',
    'sh', 'php', 'phtml', 'js', 'mjs', 'html', 'htm', 'svg', 'py', 'vbs', 'ps1',
]

DEFAULT_PAGE_SIZE = 20

# آدرس پایه فرانت‌اند (برای ساخت لینک ایمیل بازیابی رمز)
FRONTEND_URL = env_str('FRONTEND_URL', 'http://localhost:8000')

# مسیر پوشه فرانت‌اند — توسط / سرو می‌شود تا اپ با API هم‌مبدأ باشد
FRONTEND_DIR = env_str('FRONTEND_DIR', str(BASE_DIR.parent / 'frontend'))
