"""ویوهای محتوا — یک Base مشترک برای همه ماژول‌ها (CRUD + انتشار + ترتیب + فعال/غیرفعال)"""
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from audit.services import log_activity
from core import roles
from core.mixins import AuditLogMixin
from core.permissions import CanDeleteContent, IsStaffRole, role_required
from core.utils import unique_slugify

CONTENT_ROLES = (roles.ADMIN, roles.CONTENT_MANAGER, roles.EDITOR)


class BaseContentViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """
    ویوست پایه ماژول‌های محتوایی:
    - CRUD کامل با جستجو/فیلتر/مرتب‌سازی
    - publish / unpublish / toggle (فعال-غیرفعال) / duplicate / reorder
    """
    permission_required = CONTENT_ROLES
    delete_roles_required = False
    publishable = True
    slug_source = 'title'

    def get_permissions(self):
        if self.action == 'destroy':
            if self.delete_roles_required:
                return [IsAuthenticated(), CanDeleteContent()]
            return [IsAuthenticated(), role_required(roles.ADMIN, roles.CONTENT_MANAGER)()]
        return [IsAuthenticated(), role_required(*self.permission_required)()]

    # ---------- اکشن‌های مشترک ----------
    @action(detail=True, methods=['post'], url_path='publish')
    def publish(self, request, pk=None):
        if not self.publishable:
            return Response({'success': False, 'message': 'این مدل وضعیت انتشار ندارد.'},
                            status=status.HTTP_400_BAD_REQUEST)
        obj = self.get_object()
        obj.publish()
        log_activity(request, 'publish', instance=obj)
        return Response({'success': True, 'message': 'با موفقیت منتشر شد.', 'status': obj.status})

    @action(detail=True, methods=['post'], url_path='unpublish')
    def unpublish(self, request, pk=None):
        if not self.publishable:
            return Response({'success': False, 'message': 'این مدل وضعیت انتشار ندارد.'},
                            status=status.HTTP_400_BAD_REQUEST)
        obj = self.get_object()
        obj.unpublish()
        log_activity(request, 'unpublish', instance=obj)
        return Response({'success': True, 'message': 'انتشار لغو شد.', 'status': obj.status})

    @action(detail=True, methods=['post'], url_path='toggle')
    def toggle_active(self, request, pk=None):
        obj = self.get_object()
        obj.is_active = not obj.is_active
        obj.save(update_fields=['is_active'])
        log_activity(request, 'status_change', instance=obj, extra={'is_active': obj.is_active})
        return Response({'success': True, 'is_active': obj.is_active,
                         'message': 'فعال شد.' if obj.is_active else 'غیرفعال شد.'})

    @action(detail=True, methods=['post'], url_path='duplicate')
    def duplicate(self, request, pk=None):
        obj = self.get_object()
        new_obj = obj._meta.model.objects.get(pk=obj.pk)
        new_obj.pk = None
        new_obj.id = None
        if hasattr(new_obj, 'slug'):
            new_obj.slug = unique_slugify(type(obj), f'{obj.slug}-copy' if obj.slug else obj.title)
        if hasattr(new_obj, 'title'):
            new_obj.title = f'{obj.title} (کپی)'
        if hasattr(new_obj, 'status'):
            new_obj.status = type(obj).Status.DRAFT
        new_obj.is_active = False
        new_obj.created_by = request.user
        if hasattr(new_obj, 'sort_order'):
            new_obj.sort_order = type(obj).next_order()
        new_obj.save()
        log_activity(request, 'duplicate', instance=new_obj)
        serializer = self.get_serializer(new_obj)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='reorder')
    def reorder(self, request):
        """body: {"ordered_ids": [...]} — ترتیب امن در سرور"""
        ordered_ids = request.data.get('ordered_ids') or []
        if not isinstance(ordered_ids, list) or not ordered_ids:
            return Response({'success': False, 'message': 'لیست ordered_ids الزامی است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        model = self.queryset.model
        if not issubclass(model, __import__('core.models', fromlist=['OrderedModel']).OrderedModel):
            return Response({'success': False, 'message': 'این ماژول ترتیب‌پذیر نیست.'},
                            status=status.HTTP_400_BAD_REQUEST)
        objs = model.objects.filter(id__in=ordered_ids)
        if objs.count() != len(set(ordered_ids)):
            return Response({'success': False, 'message': 'یک یا چند مورد یافت نشد.'},
                            status=status.HTTP_400_BAD_REQUEST)
        order_map = {int(sid): idx + 1 for idx, sid in enumerate(ordered_ids)}
        for obj in objs:
            obj.sort_order = order_map[obj.id]
        model.objects.bulk_update(objs, ['sort_order'])
        log_activity(request, 'reorder', model_name=model.__name__, extra={'ordered_ids': ordered_ids})
        return Response({'success': True, 'message': 'ترتیب ذخیره شد.'})
