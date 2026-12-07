"""سرویس ثبت فعالیت + ویوهای تاریخچه"""
from core.utils import get_client_ip, get_client_user_agent


def log_activity(request, action, instance=None, model_name=None, object_id=None,
                 object_repr=None, extra=None, user=None):
    """
    ثبت یک ردیف در تاریخچه تغییرات.
    - instance: شیء مدل (برای استخراج خودکار model/id/repr)
    - extra: جزئیات اضافی (dict) در changes ذخیره می‌شود
    - user: کاربر صریح (مثلاً در لاگین که request.user هنوز Anonymous است)
    """
    from audit.models import ActivityLog

    if instance is not None:
        model_name = model_name or instance.__class__.__name__
        object_id = object_id or str(getattr(instance, 'pk', ''))
        if object_repr is None:
            object_repr = str(instance)[:255]

    if user is None:
        user = getattr(request, 'user', None)
    is_authed = bool(user and getattr(user, 'is_authenticated', False))

    ActivityLog.objects.create(
        user=user if is_authed else None,
        username_snapshot=user.username if is_authed else '',
        action=action,
        model_name=model_name or '',
        object_id=str(object_id) if object_id is not None else '',
        object_repr=(object_repr or '')[:255],
        changes=extra or {},
        ip_address=get_client_ip(request) or None if request else None,
        user_agent=get_client_user_agent(request) if request else '',
    )
