"""ویوهای کتابخانه رسانه"""
import os

from django.db.models import Count
from django.http import FileResponse
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from audit.services import log_activity
from core.mixins import AuditLogMixin
from core.permissions import (CanDeleteContent, IsStaffRole, RolePermission,
                              role_required)
from core import roles
from media_library.models import MediaCategory, MediaFile
from media_library import serializers as media_serializers
from media_library.services import (compute_checksum, delete_media_file,
                                    generate_thumbnail, get_media_usages)


class MediaCategoryViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """دسته‌بندی فایل‌ها"""
    queryset = MediaCategory.objects.annotate(_files_count=Count('files')).all()
    serializer_class = media_serializers.MediaCategorySerializer
    permission_classes = [IsStaffRole]
    search_fields = ['name', 'slug']
    ordering_fields = ['name', 'created_at']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsStaffRole()]
        return [RolePermission(allowed_roles=(roles.SUPER_ADMIN, roles.ADMIN, roles.MEDIA_MANAGER,
                                              roles.CONTENT_MANAGER))]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.files.count():
            return Response({'success': False,
                             'message': 'این دسته فایل دارد؛ ابتدا فایل‌ها را منتقل یا حذف کنید.'},
                            status=status.HTTP_409_CONFLICT)
        return super().destroy(request, *args, **kwargs)


class MediaFileViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """
    مدیریت فایل‌های رسانه:
    - آپلود با اعتبارسنجی امنیتی (MIME واقعی، پسوند، حجم، مسدودسازی فایل اجرایی)
    - جستجو و فیلتر بر اساس نوع/دسته/کاربر
    - حذف با بررسی وابستگی‌ها (فایل در حال استفاده بدون force حذف نمی‌شود)
    - جایگزینی فایل، مشاهده usage، دانلود امن فایل‌های خصوصی
    """
    queryset = MediaFile.objects.select_related('category', 'uploaded_by').all()
    parser_classes = [MultiPartParser, FormParser]
    filterset_fields = ['media_type', 'category', 'uploaded_by', 'is_public']
    search_fields = ['title', 'original_filename', 'alt_text', 'caption']
    ordering_fields = ['created_at', 'file_size', 'title']

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'stats', 'usage'):
            return [IsStaffRole()]
        if self.action == 'destroy':
            return [CanDeleteContent()]
        if self.action == 'download':
            return []  # دسترسی در خود اکشن بررسی می‌شود
        return [RolePermission(allowed_roles=(roles.SUPER_ADMIN, roles.ADMIN, roles.MEDIA_MANAGER,
                                              roles.CONTENT_MANAGER))]

    def get_serializer_class(self):
        if self.action == 'create':
            return media_serializers.MediaUploadSerializer
        if self.action in ('update', 'partial_update'):
            return media_serializers.MediaFileUpdateSerializer
        return media_serializers.MediaFileSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        # محاسبه usage فقط در retrieve (گران است و در list کندی ایجاد می‌کند)
        ctx['compute_usage'] = self.action == 'retrieve'
        return ctx

    def create(self, request, *args, **kwargs):
        """آپلود — پاسخ با سریالایزر کامل (شامل id، آدرس‌ها و ابعاد)"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        output = media_serializers.MediaFileSerializer(serializer.instance,
                                                       context=self.get_serializer_context())
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    def perform_create(self, serializer):
        instance = serializer.save(uploaded_by=self.request.user)
        log_activity(self.request, 'media_upload', instance=instance,
                     model_name='MediaFile', object_id=str(instance.pk),
                     object_repr=str(instance))
        # ثبت در تلاش برای thumbnail پس از upload
        if not instance.thumbnail:
            generate_thumbnail(instance)

    def perform_update(self, serializer):
        was_public = serializer.instance.is_public
        instance = serializer.save()
        if was_public != instance.is_public:
            log_activity(self.request, 'update', instance=instance, model_name='MediaFile',
                         object_id=str(instance.pk), object_repr=str(instance),
                         extra={'is_public_changed': True})

    @extend_schema(tags=['کتابخانه رسانه'], summary='حذف فایل (بررسی وابستگی‌ها)')
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        force = str(request.query_params.get('force', request.data.get('force', 'false'))).lower() == 'true'
        deleted, usages = delete_media_file(instance, force=force)
        if not deleted:
            return Response({
                'success': False,
                'message': 'این فایل در حال استفاده است. برای حذف، تأیید را با پارامتر force=true ارسال کنید.',
                'errors': {'usages': usages, 'in_use_count': sum(u['count'] for u in usages)},
            }, status=status.HTTP_409_CONFLICT)
        log_activity(request, 'media_delete', model_name='MediaFile', object_id=str(instance.pk),
                     object_repr=str(instance), extra={'forced': force})
        return Response({'success': True, 'message': 'فایل حذف شد.'}, status=status.HTTP_200_OK)

    @extend_schema(tags=['کتابخانه رسانه'], summary='جایگزینی فایل')
    @action(detail=True, methods=['post'], url_path='replace')
    def replace(self, request, pk=None):
        instance = self.get_object()
        new_file = request.FILES.get('file')
        if not new_file:
            return Response({'success': False, 'message': 'فایل جدید ارسال نشده است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        from core.file_security import validate_uploaded_file
        info = validate_uploaded_file(new_file)
        # حذف فایل و thumbnail قدیمی از دیسک
        old_paths = []
        if instance.file:
            old_paths.append(instance.file.path)
        if instance.thumbnail:
            old_paths.append(instance.thumbnail.path)
        instance.file = new_file
        instance.original_filename = new_file.name[:255]
        instance.media_type = info['media_type']
        instance.mime_type = info['mime']
        instance.file_size = info['size']
        instance.width, instance.height = info.get('width'), info.get('height')
        instance.save()
        instance.checksum = compute_checksum(instance)
        instance.save(update_fields=['checksum'])
        generate_thumbnail(instance)
        for path in old_paths:
            try:
                if path and os.path.exists(path):
                    os.remove(path)
            except OSError:
                pass
        log_activity(request, 'update', instance=instance, model_name='MediaFile',
                     object_id=str(instance.pk), object_repr=str(instance), extra={'replaced_file': True})
        return Response(media_serializers.MediaFileSerializer(instance, context={'request': request}).data)

    @extend_schema(tags=['کتابخانه رسانه'], summary='محل‌های استفاده از فایل')
    @action(detail=True, methods=['get'], url_path='usage')
    def usage(self, request, pk=None):
        usages = get_media_usages(self.get_object())
        return Response({'in_use': bool(usages), 'usages': usages})

    @extend_schema(tags=['کتابخانه رسانه'], summary='دانلود فایل (شامل فایل‌های خصوصی)')
    @action(detail=True, methods=['get'], url_path='download')
    def download(self, request, pk=None):
        instance = self.get_object()
        if not instance.is_public:
            user = request.user
            if not (user.is_authenticated and (user.is_superuser or user.role)):
                return Response({'success': False, 'message': 'دسترسی به این فایل خصوصی مجاز نیست.'},
                                status=status.HTTP_403_FORBIDDEN)
        if not instance.file:
            return Response({'success': False, 'message': 'فایلی موجود نیست.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            response = FileResponse(instance.file.open('rb'),
                                    content_type=instance.mime_type or 'application/octet-stream')
            filename = instance.original_filename or os.path.basename(instance.file.name)
            response['Content-Disposition'] = f'inline; filename="{filename}"'
            return response
        except (ValueError, FileNotFoundError):
            return Response({'success': False, 'message': 'فایل روی دیسک یافت نشد.'},
                            status=status.HTTP_404_NOT_FOUND)

    @extend_schema(tags=['کتابخانه رسانه'], summary='آمار کتابخانه')
    @action(detail=False, methods=['get'], url_path='stats')
    def stats(self, request):
        from django.db.models import Count, Sum
        by_type = dict(MediaFile.objects.values_list('media_type').annotate(c=Count('id')).order_by())
        agg = MediaFile.objects.aggregate(total=Count('id'), total_size=Sum('file_size'))
        return Response({
            'total': agg['total'] or 0,
            'by_type': by_type,
            'total_size': agg['total_size'] or 0,
        })
