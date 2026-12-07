"""سرویس‌های اسلایدشو + ویوهای مدیریت"""
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from audit.services import log_activity
from core import roles
from core.mixins import AuditLogMixin
from core.permissions import CanDeleteContent, IsStaffRole, role_required
from sliders.models import SliderGroup, Slide
from sliders.serializers import SlideSerializer, SliderGroupSerializer


class SlideViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """
    CRUD کامل اسلایدها: ایجاد، ویرایش، حذف، تکثیر، فعال/غیرفعال، تغییر ترتیب
    فیلتر بر اساس گروه: ?group=hero
    """
    queryset = Slide.objects.select_related('group', 'image_desktop', 'image_mobile', 'video', 'cover_image').all()
    serializer_class = SlideSerializer
    filterset_fields = ['group', 'is_active', 'transition_type']
    search_fields = ['badge', 'title', 'subtitle']
    ordering_fields = ['sort_order', 'created_at']

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAuthenticated(), CanDeleteContent()]
        return [IsAuthenticated(), role_required(roles.ADMIN, roles.CONTENT_MANAGER, roles.EDITOR)()]

    def perform_create(self, serializer):
        if not serializer.validated_data.get('sort_order'):
            serializer.validated_data['sort_order'] = Slide.next_order(
                Slide.objects.filter(group=serializer.validated_data.get('group')))
        super().perform_create(serializer)

    @extend_schema(tags=['اسلایدشو'], summary='فعال/غیرفعال کردن اسلاید')
    @action(detail=True, methods=['post'], url_path='toggle')
    def toggle_active(self, request, pk=None):
        slide = self.get_object()
        slide.is_active = not slide.is_active
        slide.save(update_fields=['is_active'])
        log_activity(request, 'status_change', model_name='Slide', object_id=str(slide.pk),
                     object_repr=str(slide), extra={'is_active': slide.is_active})
        return Response({'success': True, 'is_active': slide.is_active})

    @extend_schema(tags=['اسلایدشو'], summary='تکثیر اسلاید')
    @action(detail=True, methods=['post'], url_path='duplicate')
    def duplicate(self, request, pk=None):
        slide = self.get_object()
        new_slide = Slide.objects.create(
            group=slide.group, badge=slide.badge, title=slide.title, subtitle=slide.subtitle,
            description=slide.description, image_desktop=slide.image_desktop,
            image_mobile=slide.image_mobile, video=slide.video, cover_image=slide.cover_image,
            external_image_url=slide.external_image_url,
            button1_text=slide.button1_text, button1_link=slide.button1_link,
            button1_style=slide.button1_style, button2_text=slide.button2_text,
            button2_link=slide.button2_link, button2_style=slide.button2_style,
            extra_buttons=slide.extra_buttons, transition_type=slide.transition_type,
            display_duration=slide.display_duration, is_active=False,
            sort_order=Slide.next_order(Slide.objects.filter(group=slide.group)),
        )
        log_activity(request, 'duplicate', model_name='Slide', object_id=str(new_slide.pk),
                     object_repr=str(new_slide))
        return Response(SlideSerializer(new_slide, context={'request': request}).data,
                        status=status.HTTP_201_CREATED)

    @extend_schema(tags=['اسلایدشو'], summary='تغییر ترتیب اسلایدها')
    @action(detail=False, methods=['post'], url_path='reorder')
    def reorder(self, request):
        ordered_ids = request.data.get('ordered_ids') or []
        if not isinstance(ordered_ids, list) or not ordered_ids:
            return Response({'success': False, 'message': 'لیست ordered_ids الزامی است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        slides = Slide.objects.filter(id__in=ordered_ids)
        if slides.count() != len(set(ordered_ids)):
            return Response({'success': False, 'message': 'یک یا چند اسلاید یافت نشد.'},
                            status=status.HTTP_400_BAD_REQUEST)
        order_map = {int(sid): idx + 1 for idx, sid in enumerate(ordered_ids)}
        for slide in slides:
            slide.sort_order = order_map[slide.id]
        Slide.objects.bulk_update(slides, ['sort_order'])
        log_activity(request, 'reorder', model_name='Slide', extra={'ordered_ids': ordered_ids})
        return Response({'success': True, 'message': 'ترتیب اسلایدها ذخیره شد.'})


class SliderGroupViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """مدیریت گروه‌های اسلایدشو"""
    queryset = SliderGroup.objects.prefetch_related('slides').all()
    serializer_class = SliderGroupSerializer
    filterset_fields = ['is_active']
    search_fields = ['name', 'code']

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAuthenticated(), CanDeleteContent()]
        if self.action in ('list', 'retrieve'):
            return [IsStaffRole()]
        return [IsAuthenticated(), role_required(roles.ADMIN, roles.CONTENT_MANAGER)()]


# ---------- API عمومی ----------
def slides_for_frontend(request, code='hero'):
    """اسلایدهای فعال گروه — دقیقاً در فرمت فرانت‌اند"""
    group = SliderGroup.objects.filter(code=code, is_active=True).first()
    if not group:
        return []
    result = []
    for slide in group.slides.filter(is_active=True).order_by('sort_order'):
        image = None
        if slide.image_desktop and slide.image_desktop.file:
            try:
                image = request.build_absolute_uri(slide.image_desktop.file.url) if request \
                    else slide.image_desktop.file.url
            except (ValueError, AttributeError):
                image = None
        elif slide.external_image_url:
            image = slide.external_image_url
        elif slide.cover_image and slide.cover_image.file:
            try:
                image = request.build_absolute_uri(slide.cover_image.file.url) if request \
                    else slide.cover_image.file.url
            except (ValueError, AttributeError):
                image = None
        buttons = []
        if slide.button1_text:
            buttons.append({'text': slide.button1_text, 'link': slide.button1_link, 'type': slide.button1_style})
        if slide.button2_text:
            buttons.append({'text': slide.button2_text, 'link': slide.button2_link, 'type': slide.button2_style})
        for b in (slide.extra_buttons or []):
            if isinstance(b, dict) and b.get('text'):
                buttons.append({'text': b['text'], 'link': b.get('link', '#'), 'type': b.get('type', 'primary')})
        result.append({
            'id': slide.pk, 'badge': slide.badge, 'title': slide.title,
            'subtitle': slide.subtitle, 'image': image,
            'buttons': buttons, 'active': slide.is_active, 'order': slide.sort_order,
            'transition': slide.transition_type, 'duration': slide.display_duration,
        })
    return result
