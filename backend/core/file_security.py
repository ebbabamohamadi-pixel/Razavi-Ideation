"""
امنیت آپلود فایل:
- تشخیص MIME واقعی با بررسی امضای بایت‌های فایل (magic numbers) — بدون وابستگی به libmagic
- تقاطع پسوند / MIME / محتوای واقعی
- مسدودسازی فایل‌های اجرایی و اسکریپت
- محدودیت حجم
"""
import binascii
import os
import uuid
from datetime import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

# امضاهای بایتی شناخته‌شده: mime -> لیستی از (offset, signature, mask)
MAGIC_SIGNATURES = [
    ('image/jpeg', [(0, b'\xff\xd8\xff', None)]),
    ('image/png', [(0, b'\x89PNG\r\n\x1a\n', None)]),
    ('image/gif', [(0, b'GIF87a', None), (0, b'GIF89a', None)]),
    ('image/webp', [(0, b'RIFF', None)]),   # بایت‌های 8-11 = WEBP
    ('image/bmp', [(0, b'BM', None)]),
    ('application/pdf', [(0, b'%PDF-', None)]),
    ('video/mp4', [(4, b'ftyp', None)]),
    ('video/webm', [(0, b'\x1a\x45\xdf\xa3', None)]),
    ('application/zip', [(0, b'PK\x03\x04', None)]),   # docx/xlsx/pptx/zip
    ('application/x-rar', [(0, b'Rar!\x1a\x07', None)]),
    ('audio/mpeg', [(0, b'ID3', None), (0, b'\xff\xfb', None), (0, b'\xff\xf3', None), (0, b'\xff\xf2', None)]),
    ('video/quicktime', [(4, b'ftypqt', None)]),
]

EXT_TO_MIME = {
    'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png', 'gif': 'image/gif',
    'webp': 'image/webp', 'bmp': 'image/bmp',
    'mp4': 'video/mp4', 'm4v': 'video/mp4', 'webm': 'video/webm', 'mov': 'video/quicktime',
    'pdf': 'application/pdf',
    'doc': 'application/msword',
    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'xls': 'application/vnd.ms-excel',
    'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'ppt': 'application/vnd.ms-powerpoint',
    'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'txt': 'text/plain',
    'zip': 'application/zip', 'rar': 'application/x-rar', '7z': 'application/x-7z-compressed',
}

MIME_TO_TYPE = {
    'image/jpeg': 'image', 'image/png': 'image', 'image/gif': 'image',
    'image/webp': 'image', 'image/bmp': 'image',
    'video/mp4': 'video', 'video/webm': 'video', 'video/quicktime': 'video',
    'audio/mpeg': 'audio',
    'application/pdf': 'document',
    'application/msword': 'document',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'document',
    'application/vnd.ms-excel': 'document',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'document',
    'application/vnd.ms-powerpoint': 'document',
    'application/vnd.openxmlformats-officedocument.presentationml.presentation': 'document',
    'text/plain': 'document',
    'application/zip': 'archive', 'application/x-rar': 'archive',
    'application/x-7z-compressed': 'archive',
}


def sniff_mime(file_obj):
    """تشخیص MIME واقعی از امضای بایت‌های ابتدای فایل"""
    current = file_obj.tell()
    header = file_obj.read(64)
    file_obj.seek(current)
    if not header:
        return None
    for mime, signatures in MAGIC_SIGNATURES:
        for offset, sig, _mask in signatures:
            if len(header) >= offset + len(sig) and header[offset:offset + len(sig)] == sig:
                if mime == 'image/webp':
                    if len(header) >= 12 and header[8:12] == b'WEBP':
                        return mime
                    continue
                if mime == 'video/quicktime':
                    if header[8:12] in (b'qt  ', b'moov'):
                        return mime
                    return 'video/mp4'  # فایل‌های MP4 و MOV هر دو ftyp دارند
                return mime
    return None


def get_extension(filename):
    if '.' not in str(filename):
        return ''
    return str(filename).rsplit('.', 1)[-1].lower().strip()


def get_allowed_config():
    """پیکربندی فرمت‌های مجاز — از تنظیمات سایت (پنل مدیریت) یا پیش‌فرض settings"""
    from settings_app.models import SiteSetting
    try:
        setting = SiteSetting.get_solo()
        if setting.allowed_upload_extensions:
            return setting.allowed_upload_extensions, setting.max_upload_size_mb
    except Exception:
        pass
    return settings.MEDIA_ALLOWED_EXTENSIONS, settings.MAX_UPLOAD_SIZE_MB


def validate_uploaded_file(django_file, original_filename=None):
    """
    اعتبارسنجی کامل امنیتی فایل آپلودی.
    در صورت نامعتبر بودن: ValidationError با پیام فارسی.
    بازگشتی: dict شامل mime واقعی، پسوند، نوع رسانه، ابعاد (تصاویر).
    """
    original_filename = original_filename or (django_file.name or 'file')

    # ۱) مسدودسازی پسوندهای خطرناک — همیشه
    ext = get_extension(original_filename)
    if not ext:
        raise ValidationError(_('فایل باید پسوند داشته باشد.'))
    if ext in settings.MEDIA_ALWAYS_BLOCKED_EXTENSIONS:
        raise ValidationError(_('آپلود فایل با پسوند «%(ext)s» مجاز نیست.') % {'ext': ext})

    # ۲) پسوند باید جزو لیست قابل تنظیم باشد
    allowed_extensions, max_size_mb = get_allowed_config()
    allowed_exts = {e.lower() for exts in allowed_extensions.values() for e in exts}
    if ext not in allowed_exts:
        raise ValidationError(
            _('پسوند «%(ext)s» مجاز نیست. پسوندهای مجاز: %(allowed)s') % {
                'ext': ext, 'allowed': '، '.join(sorted(allowed_exts)),
            }
        )

    # ۳) حجم فایل
    size = django_file.size
    if size == 0:
        raise ValidationError(_('فایل خالی است.'))
    if size > max_size_mb * 1024 * 1024:
        raise ValidationError(_('حجم فایل بیش از %(limit)s مگابایت است.') % {'limit': max_size_mb})

    # ۴) تشخیص MIME واقعی از محتوا
    try:
        real_mime = sniff_mime(django_file)
    except (binascii.Error, OSError):
        raise ValidationError(_('خواندن محتوای فایل ممکن نشد؛ فایل احتمالاً خراب است.'))

    if real_mime is None:
        raise ValidationError(_('نوع فایل شناسایی نشد یا پشتیبانی نمی‌شود.'))

    expected_mime = EXT_TO_MIME.get(ext)
    # محتوا باید با پسوند سازگار باشد (مثلاً فایل exe با پسوند jpg رد می‌شود)
    if expected_mime and real_mime != expected_mime:
        # اجازه حاشیه امن: mp4/m4v/quicktime و zip-based office formats
        compatible = {
            frozenset({'video/mp4', 'video/quicktime'}),
            frozenset({'application/zip'}),
        }
        pair = frozenset({real_mime, expected_mime})
        if pair not in compatible:
            raise ValidationError(
                _('محتوای واقعی فایل با پسوند آن همخوانی ندارد (نوع واقعی: %(mime)s).') % {'mime': real_mime}
            )

    media_type = MIME_TO_TYPE.get(real_mime, 'other')

    result = {
        'mime': real_mime,
        'extension': ext,
        'media_type': media_type,
        'size': size,
        'width': None,
        'height': None,
    }

    # ۵) اعتبارسنجی عمیق تصاویر با Pillow (پردازش تصاویر خراب/مخرب)
    if media_type == 'image':
        from PIL import Image
        from io import BytesIO
        current = django_file.tell()
        django_file.seek(0)
        try:
            img = Image.open(django_file)
            img.verify()
            django_file.seek(0)
            img = Image.open(django_file)
            result['width'], result['height'] = img.size
        except Exception:
            raise ValidationError(_('فایل تصویر خراب یا نامعتبر است.'))
        finally:
            django_file.seek(current)

    # ۶) بررسی هدر فایل‌های zip-based (docx/xlsx) — باید محتویات معتبر داشته باشند
    if ext in ('docx', 'xlsx', 'pptx') and real_mime == 'application/zip':
        import zipfile
        current = django_file.tell()
        django_file.seek(0)
        try:
            with zipfile.ZipFile(django_file) as zf:
                names = zf.namelist()
            if not any(n.startswith(('word/', 'xl/', 'ppt/')) for n in names):
                raise ValidationError(_('فایل آفیس نامعتبر است.'))
        except zipfile.BadZipFile:
            raise ValidationError(_('فایل آفیس خراب است.'))
        finally:
            django_file.seek(current)

    return result


def media_file_upload_path(instance, filename):
    """نام‌گذاری امن فایل: مسیر بر اساس نوع و تاریخ + نام UUID (جلوگیری از Path Traversal)"""
    ext = get_extension(filename)
    now = datetime.now()
    safe_name = f'{uuid.uuid4().hex}.{ext}' if ext else uuid.uuid4().hex
    if not instance.is_public:
        # فایل‌های خصوصی خارج از مسیر public /media/ و فقط از طریق API احرازهویت‌شده سرو می‌شوند
        return os.path.join('private', now.strftime('%Y/%m'), safe_name)
    return os.path.join('media', f'{instance.media_type}s', now.strftime('%Y/%m'), safe_name)
