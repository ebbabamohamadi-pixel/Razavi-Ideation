"""ویوهای منو + سرویس خروجی عمومی"""
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from audit.services import log_activity
from core import roles
from core.mixins import AuditLogMixin
from core.permissions import CanDeleteContent, IsStaffRole, role_required
from navigation.models import Menu, MenuItem
from navigation.serializers import MenuSerializer, MenuItemSerializer


class MenuViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """مدیریت منوها — فیلتر با کد: ?code=main"""
    queryset = Menu.objects.prefetch_related('items').all()
    serializer_class = MenuSerializer
    filterset_fields = ['is_active', 'code']
    search_fields = ['name', 'code']

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAuthenticated(), CanDeleteContent()]
        if self.action in ('list', 'retrieve'):
            return [IsStaffRole()]
        return [IsAuthenticated(), role_required(roles.ADMIN, roles.CONTENT_MANAGER)()]


class MenuItemViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """
    مدیریت آیتم‌های منو: ویرایش عنوان، URL، مقصد داخلی، آیکون، ترتیب، زیرمنو، فعال/غیرفعال
    فیلتر: ?menu=main یا ?parent=<id>
    """
    queryset = MenuItem.objects.select_related('menu', 'page', 'parent').all()
    serializer_class = MenuItemSerializer
    filterset_fields = ['menu', 'parent', 'is_active']
    search_fields = ['title', 'anchor', 'url']
    ordering_fields = ['sort_order']

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAuthenticated(), CanDeleteContent()]
        return [IsAuthenticated(), role_required(roles.ADMIN, roles.CONTENT_MANAGER)()]

    def perform_create(self, serializer):
        if not serializer.validated_data.get('sort_order'):
            menu = serializer.validated_data.get('menu')
            parent = serializer.validated_data.get('parent')
            qs = MenuItem.objects.filter(menu=menu, parent=parent) if menu else MenuItem.objects.all()
            serializer.validated_data['sort_order'] = MenuItem.next_order(qs)
        super().perform_create(serializer)

    @extend_schema(tags=['منوها'], summary='فعال/غیرفعال کردن آیتم منو')
    @action(detail=True, methods=['post'], url_path='toggle')
    def toggle_active(self, request, pk=None):
        item = self.get_object()
        item.is_active = not item.is_active
        item.save(update_fields=['is_active'])
        log_activity(request, 'status_change', model_name='MenuItem', object_id=str(item.pk),
                     object_repr=item.title, extra={'is_active': item.is_active})
        return Response({'success': True, 'is_active': item.is_active})

    @extend_schema(tags=['منوها'], summary='تغییر ترتیب آیتم‌های منو')
    @action(detail=False, methods=['post'], url_path='reorder')
    def reorder(self, request):
        ordered_ids = request.data.get('ordered_ids') or []
        if not isinstance(ordered_ids, list) or not ordered_ids:
            return Response({'success': False, 'message': 'لیست ordered_ids الزامی است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        items = MenuItem.objects.filter(id__in=ordered_ids)
        if items.count() != len(set(ordered_ids)):
            return Response({'success': False, 'message': 'یک یا چند آیتم یافت نشد.'},
                            status=status.HTTP_400_BAD_REQUEST)
        order_map = {int(sid): idx + 1 for idx, sid in enumerate(ordered_ids)}
        for item in items:
            item.sort_order = order_map[item.id]
        MenuItem.objects.bulk_update(items, ['sort_order'])
        log_activity(request, 'reorder', model_name='MenuItem', extra={'ordered_ids': ordered_ids})
        return Response({'success': True, 'message': 'ترتیب منو ذخیره شد.'})


# ---------- API عمومی ----------
def menu_for_frontend(request=None, code='main'):
    """
    منوی عمودی ثابت سایت — دقیقاً در فرمت فرانت‌اند فعلی:
    [{id: 'prizes', label: 'جوایز', icon: '🏆', active: true, order: 5, children: [...]}]
    ساختار و ظاهر فعلی منو توسط بک‌اند تغییر نمی‌کند؛ فقط داده ارائه می‌شود.
    """
    menu = Menu.objects.filter(code=code, is_active=True).first()
    if not menu:
        return []

    def serialize_item(item):
        children = [serialize_item(c) for c in
                    item.children.filter(is_active=True).order_by('sort_order')]
        data = {
            'id': item.anchor or (item.page.slug if item.page else ''),
            'pk': item.pk,
            'label': item.title,
            'icon': item.icon,
            'href': item.href,
            'active': item.is_active,
            'order': item.sort_order,
            'open_in_new_tab': item.open_in_new_tab,
        }
        if children:
            data['children'] = children
        return data

    return [serialize_item(i) for i in menu.items.filter(is_active=True, parent__isnull=True)
            .order_by('sort_order')]
