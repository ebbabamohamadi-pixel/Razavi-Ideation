"""
Mixinهای مشترک ViewSet — ثبت خودکار تاریخچه تغییرات در audit
"""
from core.utils import get_client_ip, get_client_user_agent


def _serialize_instance(instance):
    """نمایش خلاصه شیء برای لاگ"""
    for attr in ('title', 'name', 'full_name', 'question', 'tracking_code', 'site_name', 'label', 'value', 'rank_title'):
        if hasattr(instance, attr):
            return str(getattr(instance, attr))[:200]
    return f'{instance.__class__.__name__} #{instance.pk}'


class AuditLogMixin:
    """
    ثبت خودکار create/update/delete در ActivityLog.
    اگر مدل فیلد created_by/updated_by داشته باشد، خودکار پر می‌شود.
    برای اکشن‌های سفارشی، مستقیماً audit.services.log_activity را صدا بزنید.
    """

    @staticmethod
    def _has_field(model, field_name):
        try:
            return field_name in {f.name for f in model._meta.fields}
        except Exception:
            return False

    def perform_create(self, serializer):
        kwargs = {}
        if self._has_field(serializer.Meta.model, 'created_by') \
                and getattr(self.request.user, 'is_authenticated', False):
            kwargs['created_by'] = self.request.user
        instance = serializer.save(**kwargs)
        self._log('create', instance)

    def perform_update(self, serializer):
        kwargs = {}
        if self._has_field(serializer.Meta.model, 'updated_by') \
                and getattr(self.request.user, 'is_authenticated', False):
            kwargs['updated_by'] = self.request.user
        instance = serializer.save(**kwargs)
        self._log('update', instance)

    def perform_destroy(self, instance):
        self._log('delete', instance)
        instance.delete()

    def _log(self, action, instance):
        from audit.services import log_activity
        log_activity(
            request=self.request,
            action=action,
            instance=instance,
            model_name=instance.__class__.__name__,
            object_id=str(getattr(instance, 'pk', '')),
            object_repr=_serialize_instance(instance),
        )
