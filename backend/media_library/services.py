"""
سرویس‌های رسانه: thumbnail، checksum، بررسی وابستگی (usage) قبل از حذف
"""
import hashlib
import json

from django.apps import apps
from django.core.files.base import ContentFile
from PIL import Image
from io import BytesIO

THUMBNAIL_SIZE = (400, 400)
THUMBNAIL_QUALITY = 82

# فیلدهای JSON که ممکن است آدرس/شناسه رسانه در آن‌ها ذخیره شده باشد — توسط اپ‌ها ثبت می‌شود
_JSON_MEDIA_FIELDS = []


def register_json_media_field(model, field_name):
    """ثبت فیلد JSON حاوی ارجاع به رسانه (در apps.ready() هر اپ)"""
    if (model, field_name) not in _JSON_MEDIA_FIELDS:
        _JSON_MEDIA_FIELDS.append((model, field_name))


def generate_thumbnail(instance, commit=True):
    """تولید تصویر بندانگشتی برای تصاویر (حداکثر ۴۰۰px)"""
    if instance.media_type != 'image' or not instance.file:
        return False
    try:
        instance.file.open('rb')
        img = Image.open(instance.file)
        img = img.convert('RGB') if img.mode in ('RGBA', 'P', 'LA') else img
        img.thumbnail(THUMBNAIL_SIZE)
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=THUMBNAIL_QUALITY)
        buffer.seek(0)
        if instance.thumbnail:
            instance.thumbnail.delete(save=False)
        instance.thumbnail.save(
            f'{instance.pk or "new"}_thumb.jpg', ContentFile(buffer.read()), save=commit)
        return True
    except Exception:
        return False
    finally:
        if hasattr(instance.file, 'close'):
            instance.file.close()


def compute_checksum(instance):
    """محاسبه چک‌سام SHA-256 فایل (برای تشخیص فایل تکراری)"""
    if not instance.file:
        return ''
    try:
        instance.file.open('rb')
        digest = hashlib.sha256()
        for chunk in instance.file.chunks():
            digest.update(chunk)
        return digest.hexdigest()
    except Exception:
        return ''
    finally:
        if hasattr(instance.file, 'close'):
            instance.file.close()


# ============================================================
#  بررسی وابستگی‌ها (در حال استفاده بودن فایل) قبل از حذف
# ============================================================
def _json_references(instance, value):
    """جستجوی بازگشتی در ساختار JSON برای آدرس/شناسه فایل"""
    file_url = None
    try:
        file_url = instance.file.url
    except Exception:
        return False
    pk_str = str(instance.pk)
    if isinstance(value, str):
        return bool(file_url and file_url in value) or value == pk_str
    if isinstance(value, int):
        return str(value) == pk_str
    if isinstance(value, dict):
        return any(_json_references(instance, v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return any(_json_references(instance, v) for v in value)
    return False


def get_media_usages(instance):
    """
    پیدا کردن همه جاهایی که فایل در حال استفاده است:
    ۱) همه FKهای پروژه که به MediaFile اشاره می‌کنند (خودکار)
    ۲) فیلدهای JSON ثبت‌شده در registry
    بازگشتی: لیست {model, model_label, field, count, objects}
    """
    usages = []
    media_model = type(instance)

    # ۱) رابطه‌های FK به MediaFile
    for model in apps.get_models():
        if model is media_model or model._meta.app_label in ('django',):
            continue
        for field in model._meta.get_fields():
            if (getattr(field, 'is_relation', False) and getattr(field, 'concrete', False)
                    and getattr(field, 'related_model', None) == media_model):
                try:
                    qs = model._default_manager.filter(**{field.name: instance})
                    count = qs.count()
                except Exception:
                    continue
                if count:
                    sample = list(qs[:3].values_list('pk', flat=True))
                    usages.append({
                        'model': f'{model._meta.app_label}.{model.__name__}',
                        'model_label': str(model._meta.verbose_name),
                        'field': field.name,
                        'count': count,
                        'sample_object_ids': [str(pk) for pk in sample],
                    })

    # ۲) ارجاع داخل فیلدهای JSON
    for model, field_name in _JSON_MEDIA_FIELDS:
        try:
            qs = model._default_manager.exclude(**{f'{field_name}__isnull': True})
            count = 0
            sample = []
            for obj_id, raw_value in qs.values_list('pk', field_name).iterator():
                try:
                    value = json.loads(raw_value) if isinstance(raw_value, str) else raw_value
                except (json.JSONDecodeError, TypeError):
                    continue
                if value and _json_references(instance, value):
                    count += 1
                    if len(sample) < 3:
                        sample.append(str(obj_id))
                    if count > 500:  # محدودیت عملکردی
                        break
            if count:
                usages.append({
                    'model': f'{model._meta.app_label}.{model.__name__}',
                    'model_label': str(model._meta.verbose_name),
                    'field': f'{field_name} (JSON)',
                    'count': count,
                    'sample_object_ids': sample,
                })
        except Exception:
            continue

    return usages


def delete_media_file(instance, force=False):
    """
    حذف امن فایل — اگر فایل در حال استفاده باشد و force=False، حذف متوقف می‌شود.
    بازگشتی: (deleted: bool, usages)
    """
    usages = get_media_usages(instance)
    if usages and not force:
        return False, usages
    file_path = instance.file.path if instance.file else None
    thumb_path = instance.thumbnail.path if instance.thumbnail else None
    instance.delete()
    for path in (file_path, thumb_path):
        if path:
            import os
            try:
                if os.path.exists(path):
                    os.remove(path)
            except OSError:
                pass
    return True, usages
