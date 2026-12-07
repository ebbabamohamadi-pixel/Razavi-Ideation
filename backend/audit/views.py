"""ویوهای تاریخچه تغییرات"""
from django.db.models import Count
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from audit.models import ActivityLog
from audit.serializers import ActivityLogSerializer
from core import roles
from core.permissions import IsSuperAdmin, role_required


class ActivityLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    تاریخچه تغییرات و گزارش فعالیت‌ها:
    - فیلتر بر اساس کاربر/عملیات/مدل/بازه زمانی
    - آمار فعالیت‌ها
    - پاکسازی تاریخچه (فقط مدیر ارشد)
    """
    queryset = ActivityLog.objects.select_related('user').all()
    serializer_class = ActivityLogSerializer
    filterset_fields = ['user', 'action', 'model_name']
    search_fields = ['username_snapshot', 'object_repr', 'object_id']
    ordering_fields = ['created_at']

    def get_permissions(self):
        if self.action == 'clear':
            return [IsAuthenticated(), IsSuperAdmin()]
        return [IsAuthenticated(), role_required(roles.ADMIN, roles.CONTENT_MANAGER,
                                                 roles.MEDIA_MANAGER)()]

    @extend_schema(tags=['تاریخچه'], summary='آمار فعالیت‌ها')
    @action(detail=False, methods=['get'], url_path='stats')
    def stats(self, request):
        by_action = dict(
            ActivityLog.objects.values_list('action').annotate(c=Count('id')).order_by()
        )
        recent_days = ActivityLog.objects.filter(created_at__gte=self._week_ago())
        return Response({
            'total': ActivityLog.objects.count(),
            'by_action': by_action,
            'last_week': recent_days.count(),
        })

    @staticmethod
    def _week_ago():
        from datetime import timedelta
        from django.utils import timezone
        return timezone.now() - timedelta(days=7)

    @extend_schema(tags=['تاریخچه'], summary='پاکسازی تاریخچه (مدیر ارشد)')
    @action(detail=False, methods=['post'], url_path='clear')
    def clear(self, request):
        keep = request.data.get('keep_last', 100)
        total = ActivityLog.objects.count()
        if isinstance(keep, int) and keep >= 0:
            ids = list(ActivityLog.objects.order_by('-created_at').values_list('id', flat=True)[:keep])
            ActivityLog.objects.exclude(id__in=ids).delete()
        else:
            ActivityLog.objects.all().delete()
        from audit.services import log_activity
        log_activity(request, 'delete', model_name='ActivityLog',
                     object_repr=f'پاکسازی تاریخچه ({total} رکورد)')
        return Response({'success': True, 'message': 'تاریخچه پاکسازی شد.',
                         'remaining': ActivityLog.objects.count()})
