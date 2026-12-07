"""ویوهای مدیریت CMS: صفحات، سکشن‌ها، آیتم‌های سکشن"""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from audit.services import log_activity
from cms.models import Page, Section, SectionItem
from cms.serializers import (PageDetailSerializer, PageListSerializer,
                             SectionItemSerializer, SectionSerializer)
from core import roles
from core.mixins import AuditLogMixin
from core.permissions import CanDeleteContent, RolePermission, role_required
from core.utils import unique_slugify


class PageViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """
    مدیریت صفحات: ایجاد، ویرایش، حذف، انتشار/لغو انتشار، ذخیره پیش‌نویس، پیش‌نمایش، سئو، ترتیب
    """
    queryset = Page.objects.prefetch_related('sections').all()
    filterset_fields = ['status', 'is_home']
    search_fields = ['title', 'slug', 'description']
    ordering_fields = ['sort_order', 'created_at', 'title']

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAuthenticated(), CanDeleteContent()]
        return [IsAuthenticated(), role_required(roles.ADMIN, roles.CONTENT_MANAGER, roles.EDITOR)()]

    def get_serializer_class(self):
        if self.action in ('list',):
            return PageListSerializer
        return PageDetailSerializer

    def perform_create(self, serializer):
        super().perform_create(serializer)

    @extend_schema(tags=['صفحات'], summary='انتشار صفحه')
    @action(detail=True, methods=['post'], url_path='publish')
    def publish(self, request, pk=None):
        page = self.get_object()
        page.publish()
        log_activity(request, 'publish', model_name='Page', object_id=str(page.pk), object_repr=page.title)
        return Response({'success': True, 'message': 'صفحه منتشر شد.', 'status': page.status})

    @extend_schema(tags=['صفحات'], summary='لغو انتشار صفحه')
    @action(detail=True, methods=['post'], url_path='unpublish')
    def unpublish(self, request, pk=None):
        page = self.get_object()
        page.unpublish()
        log_activity(request, 'unpublish', model_name='Page', object_id=str(page.pk), object_repr=page.title)
        return Response({'success': True, 'message': 'انتشار صفحه لغو شد؛ صفحه پیش‌نویس است.', 'status': page.status})

    @extend_schema(tags=['صفحات'], summary='پیش‌نمایش صفحه (شامل پیش‌نویس)')
    @action(detail=True, methods=['get'], url_path='preview')
    def preview(self, request, pk=None):
        page = self.get_object()
        from cms.web_serializers import page_payload
        return Response(page_payload(page, request))

    @extend_schema(tags=['صفحات'], summary='تکثیر صفحه')
    @action(detail=True, methods=['post'], url_path='duplicate')
    def duplicate(self, request, pk=None):
        page = self.get_object()
        new_page = Page.objects.create(
            title=f'{page.title} (کپی)',
            slug=unique_slugify(Page, f'{page.slug}-copy'),
            description=page.description, featured_image=page.featured_image,
            status=Page.Status.DRAFT, seo_title=page.seo_title,
            seo_description=page.seo_description,
            sort_order=page.sort_order + 1,
            created_by=request.user,
        )
        for section in page.sections.all():
            new_section = Section.objects.create(
                page=new_page, title=section.title,
                slug=unique_slugify(Section.objects.filter(page=new_page), section.slug, max_length=110),
                section_type=section.section_type, content=section.content,
                settings=section.settings, background_color=section.background_color,
                background_image=section.background_image, background_video=section.background_video,
                css_class=section.css_class, sort_order=section.sort_order, is_active=section.is_active,
            )
            for item in section.items.all():
                SectionItem.objects.create(
                    section=new_section, title=item.title, subtitle=item.subtitle,
                    description=item.description, body_text=item.body_text,
                    image=item.image, video=item.video, attachment=item.attachment,
                    icon=item.icon, link_url=item.link_url, link_text=item.link_text,
                    extra_data=item.extra_data, sort_order=item.sort_order, is_active=item.is_active,
                )
        log_activity(request, 'duplicate', model_name='Page', object_id=str(new_page.pk), object_repr=new_page.title)
        return Response(PageDetailSerializer(new_page, context={'request': request}).data,
                        status=status.HTTP_201_CREATED)

    @extend_schema(tags=['صفحات'], summary='تعیین به‌عنوان صفحه اصلی')
    @action(detail=True, methods=['post'], url_path='set-home')
    def set_home(self, request, pk=None):
        page = self.get_object()
        page.is_home = True
        page.save()
        log_activity(request, 'update', model_name='Page', object_id=str(page.pk), object_repr=page.title,
                     extra={'set_home': True})
        return Response({'success': True, 'message': 'این صفحه به‌عنوان صفحه اصلی سایت تعیین شد.'})


class SectionViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """
    مدیریت سکشن‌ها:
    - CRUD کامل + فعال/غیرفعال کردن + تکثیر + تغییر ترتیب + جابه‌جایی بین صفحات
    - دریافت سکشن‌های یک صفحه: ?page=<id>
    """
    queryset = Section.objects.select_related('page', 'background_image', 'background_video').prefetch_related('items')
    filterset_fields = ['page', 'section_type', 'is_active']
    search_fields = ['title', 'slug']
    ordering_fields = ['sort_order', 'created_at']
    serializer_class = SectionSerializer

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAuthenticated(), CanDeleteContent()]
        return [IsAuthenticated(), role_required(roles.ADMIN, roles.CONTENT_MANAGER, roles.EDITOR)()]

    def get_queryset(self):
        qs = super().get_queryset()
        page_id = self.request.query_params.get('page')
        if page_id:
            qs = qs.filter(page_id=page_id)
        return qs

    @extend_schema(tags=['سکشن‌ها'], summary='فعال/غیرفعال کردن سکشن')
    @action(detail=True, methods=['post'], url_path='toggle')
    def toggle_active(self, request, pk=None):
        section = self.get_object()
        section.is_active = not section.is_active
        section.save(update_fields=['is_active'])
        log_activity(request, 'status_change', model_name='Section', object_id=str(section.pk),
                     object_repr=section.title, extra={'is_active': section.is_active})
        return Response({'success': True, 'is_active': section.is_active,
                         'message': 'سکشن فعال شد.' if section.is_active else 'سکشن غیرفعال شد.'})

    @extend_schema(tags=['سکشن‌ها'], summary='تکثیر سکشن')
    @action(detail=True, methods=['post'], url_path='duplicate')
    def duplicate(self, request, pk=None):
        section = self.get_object()
        new_section = Section.objects.create(
            page=section.page, title=f'{section.title} (کپی)',
            slug=unique_slugify(Section.objects.filter(page=section.page), f'{section.slug}-copy', max_length=110),
            section_type=section.section_type, content=section.content, settings=section.settings,
            background_color=section.background_color, background_image=section.background_image,
            background_video=section.background_video, css_class=section.css_class,
            sort_order=Section.next_order(Section.objects.filter(page=section.page)),
            is_active=False,
        )
        for item in section.items.all():
            SectionItem.objects.create(
                section=new_section, title=item.title, subtitle=item.subtitle,
                description=item.description, body_text=item.body_text, image=item.image,
                video=item.video, attachment=item.attachment, icon=item.icon,
                link_url=item.link_url, link_text=item.link_text, extra_data=item.extra_data,
                sort_order=item.sort_order, is_active=item.is_active,
            )
        log_activity(request, 'duplicate', model_name='Section', object_id=str(new_section.pk),
                     object_repr=new_section.title)
        return Response(SectionSerializer(new_section, context={'request': request}).data,
                        status=status.HTTP_201_CREATED)

    @extend_schema(tags=['سکشن‌ها'], summary='تغییر ترتیب سکشن‌های یک صفحه')
    @action(detail=False, methods=['post'], url_path='reorder')
    def reorder(self, request):
        """body: {"ordered_ids": [3, 1, 2]} — ترتیب امن سمت سرور اعمال می‌شود"""
        ordered_ids = request.data.get('ordered_ids') or []
        if not isinstance(ordered_ids, list) or not ordered_ids:
            return Response({'success': False, 'message': 'لیست ordered_ids الزامی است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        sections = Section.objects.filter(id__in=ordered_ids)
        if sections.count() != len(set(ordered_ids)):
            return Response({'success': False, 'message': 'یک یا چند سکشن یافت نشد.'},
                            status=status.HTTP_400_BAD_REQUEST)
        # همه سکشن‌ها باید یک صفحه باشند
        pages = set(sections.values_list('page_id', flat=True))
        if len(pages) > 1:
            return Response({'success': False, 'message': 'همه سکشن‌ها باید متعلق به یک صفحه باشند.'},
                            status=status.HTTP_400_BAD_REQUEST)
        page_id = pages.pop()
        order_map = {int(sid): idx + 1 for idx, sid in enumerate(ordered_ids)}
        for section in sections:
            section.sort_order = order_map[section.id]
        Section.objects.bulk_update(sections, ['sort_order'])
        # پر کردن شکاف‌های ترتیب سایر سکشن‌های صفحه
        remaining = Section.objects.filter(page_id=page_id).exclude(id__in=order_map).order_by('sort_order')
        next_order = len(ordered_ids) + 1
        for section in remaining:
            section.sort_order = next_order
            next_order += 1
        Section.objects.bulk_update(remaining, ['sort_order'])
        log_activity(request, 'reorder', model_name='Section', extra={'page': page_id, 'ordered_ids': ordered_ids})
        return Response({'success': True, 'message': 'ترتیب سکشن‌ها ذخیره شد.'})

    @extend_schema(tags=['سکشن‌ها'], summary='جابه‌جایی سکشن به صفحه دیگر')
    @action(detail=True, methods=['post'], url_path='move')
    def move(self, request, pk=None):
        """body: {"target_page": <page_id>}"""
        section = self.get_object()
        target_page_id = request.data.get('target_page')
        if not target_page_id:
            return Response({'success': False, 'message': 'target_page الزامی است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        target_page = get_object_or_404(Page, pk=target_page_id)
        if section.page_id == int(target_page_id):
            return Response({'success': False, 'message': 'سکشن همین حالا در این صفحه است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        old_page = section.page
        section.page = target_page
        # رفع تضاد slug در صفحه مقصد
        if Section.objects.filter(page=target_page, slug=section.slug).exclude(pk=section.pk).exists():
            section.slug = unique_slugify(Section.objects.filter(page=target_page), section.slug, max_length=110)
        section.sort_order = Section.next_order(Section.objects.filter(page=target_page))
        section.save()
        # اصلاح ترتیب صفحه قبلی
        for idx, sec in enumerate(old_page.sections.order_by('sort_order')):
            if sec.sort_order != idx + 1:
                sec.sort_order = idx + 1
        Section.objects.bulk_update(old_page.sections.order_by('sort_order'), ['sort_order'])
        log_activity(request, 'update', model_name='Section', object_id=str(section.pk),
                     object_repr=section.title,
                     extra={'moved_from': old_page.slug, 'moved_to': target_page.slug})
        return Response(SectionSerializer(section, context={'request': request}).data)


class SectionItemViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """مدیریت آیتم‌های سکشن (عنوان، تصویر، ویدئو، دکمه، لینک، آیکون، فایل پیوست و ...)"""
    queryset = SectionItem.objects.select_related('section', 'image', 'video', 'attachment').all()
    filterset_fields = ['section', 'is_active']
    search_fields = ['title', 'subtitle', 'description', 'body_text']
    ordering_fields = ['sort_order', 'created_at']
    serializer_class = SectionItemSerializer

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAuthenticated(), CanDeleteContent()]
        return [IsAuthenticated(), role_required(roles.ADMIN, roles.CONTENT_MANAGER, roles.EDITOR)()]

    def perform_create(self, serializer):
        section = serializer.validated_data.get('section')
        if section is None and self.kwargs.get('section_pk'):
            section = get_object_or_404(Section, pk=self.kwargs['section_pk'])
            serializer.validated_data['section'] = section
        if section and not serializer.validated_data.get('sort_order'):
            serializer.validated_data['sort_order'] = SectionItem.next_order(
                SectionItem.objects.filter(section=section))
        super().perform_create(serializer)

    @extend_schema(tags=['آیتم‌های سکشن'], summary='تغییر ترتیب آیتم‌های سکشن')
    @action(detail=False, methods=['post'], url_path='reorder')
    def reorder(self, request):
        ordered_ids = request.data.get('ordered_ids') or []
        if not isinstance(ordered_ids, list) or not ordered_ids:
            return Response({'success': False, 'message': 'لیست ordered_ids الزامی است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        items = SectionItem.objects.filter(id__in=ordered_ids)
        if items.count() != len(set(ordered_ids)):
            return Response({'success': False, 'message': 'یک یا چند آیتم یافت نشد.'},
                            status=status.HTTP_400_BAD_REQUEST)
        order_map = {int(sid): idx + 1 for idx, sid in enumerate(ordered_ids)}
        for item in items:
            item.sort_order = order_map[item.id]
        SectionItem.objects.bulk_update(items, ['sort_order'])
        log_activity(request, 'reorder', model_name='SectionItem', extra={'ordered_ids': ordered_ids})
        return Response({'success': True, 'message': 'ترتیب آیتم‌ها ذخیره شد.'})
