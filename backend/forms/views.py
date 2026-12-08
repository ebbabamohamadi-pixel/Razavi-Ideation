"""ویوهای فرم‌ها: مدیریت درخواست‌ها در پنل + فرم‌های عمومی ثبت‌نام"""
import csv

from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.services import log_activity
from core import roles
from core.mixins import AuditLogMixin
from core.permissions import IsAdminOrAbove, RolePermission, role_required
from core.throttling import FormSubmitThrottle, PublicReadThrottle
from core.utils import get_client_ip
from forms.models import ContactMessage, FormDefinition, FormSubmission
from forms.serializers import (ContactMessageSerializer, FormDefinitionSerializer,
                               FormSubmissionDetailSerializer,
                               FormSubmissionListSerializer)
from forms.services import create_submission, get_registration_serializer_class


# ============================================================
#  پنل مدیریت
# ============================================================
class FormDefinitionViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """مدیریت تعریف فرم‌ها"""
    queryset = FormDefinition.objects.all()
    serializer_class = FormDefinitionSerializer
    filterset_fields = ['form_type', 'is_active']
    search_fields = ['name', 'code']
    permission_classes = [IsAuthenticated, IsAdminOrAbove]


class FormSubmissionViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """
    مشاهده و مدیریت درخواست‌های ثبت‌نام در پنل:
    - جستجو بر اساس شماره پیگیری / نام
    - فیلتر بر اساس فرم، وضعیت، بازه زمانی
    - مشاهده جزئیات، تغییر وضعیت، یادداشت، خروجی CSV
    """
    queryset = FormSubmission.objects.select_related('form', 'reviewed_by').all()
    filterset_fields = ['form', 'status', 'form__form_type']
    search_fields = ['tracking_code', 'data', 'admin_note']
    ordering_fields = ['created_at', 'status']
    permission_classes = [IsAuthenticated, role_required(roles.ADMIN, roles.CONTENT_MANAGER)]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return FormSubmissionDetailSerializer
        return FormSubmissionListSerializer

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAuthenticated(), IsAdminOrAbove()]
        return super().get_permissions()

    def perform_create(self, serializer):
        raise NotImplementedError('ثبت درخواست فقط از طریق فرم عمومی انجام می‌شود.')

    @extend_schema(tags=['فرم‌ها'], summary='تغییر وضعیت درخواست')
    @action(detail=True, methods=['post'], url_path='set-status')
    def set_status(self, request, pk=None):
        submission = self.get_object()
        new_status = request.data.get('status')
        valid_statuses = dict(FormSubmission.Status.choices)
        if new_status not in valid_statuses:
            return Response({'success': False,
                             'message': f'وضعیت نامعتبر است. مقادیر مجاز: {list(valid_statuses.keys())}'},
                            status=status.HTTP_400_BAD_REQUEST)
        submission.status = new_status
        submission.reviewed_by = request.user
        submission.reviewed_at = timezone.now()
        note = request.data.get('admin_note')
        if note is not None:
            submission.admin_note = note
        submission.save()
        log_activity(request, 'status_change', instance=submission,
                     extra={'status': new_status, 'tracking_code': submission.tracking_code})
        return Response(FormSubmissionDetailSerializer(submission, context={'request': request}).data)

    @extend_schema(tags=['فرم‌ها'], summary='افزودن/ویرایش یادداشت مدیریت')
    @action(detail=True, methods=['post'], url_path='note')
    def add_note(self, request, pk=None):
        submission = self.get_object()
        submission.admin_note = request.data.get('note', '')
        submission.save(update_fields=['admin_note'])
        log_activity(request, 'update', instance=submission, extra={'note_added': True})
        return Response({'success': True, 'admin_note': submission.admin_note})

    @extend_schema(tags=['فرم‌ها'], summary='خروجی CSV درخواست‌ها')
    @action(detail=False, methods=['get'], url_path='export')
    def export_csv(self, request):
        """خروجی CSV (سازگار با Excel فارسی) با فیلترهای فعلی"""
        from django.db.models import Q
        qs = self.filter_queryset(self.get_queryset())
        search = request.query_params.get('search')
        if search:
            qs = qs.filter(Q(tracking_code__icontains=search))

        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="submissions-{timezone.now():%Y%m%d}.csv"'
        response.write('\ufeff')  # BOM برای نمایش صحیح فارسی در Excel
        writer = csv.writer(response)
        writer.writerow(['شماره پیگیری', 'نوع فرم', 'نام/عنوان', 'وضعیت', 'تاریخ ارسال',
                         'بررسیکننده', 'یادداشت'])
        for s in qs[:5000]:
            data = s.data or {}
            name = data.get('first_name') and f"{data.get('first_name')} {data.get('last_name', '')}" or \
                   data.get('team_name') or data.get('company_name') or ''
            writer.writerow([
                s.tracking_code, s.form.get_form_type_display(), name,
                s.get_status_display(), s.created_at.strftime('%Y-%m-%d %H:%M'),
                s.reviewed_by.username if s.reviewed_by else '', s.admin_note[:200],
            ])
        log_activity(request, 'export', model_name='FormSubmission',
                     object_repr=f'{qs.count()} درخواست')
        return response


class ContactMessageViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """مدیریت پیام‌های تماس"""
    queryset = ContactMessage.objects.all()
    serializer_class = ContactMessageSerializer
    filterset_fields = ['is_read']
    search_fields = ['name', 'email', 'subject', 'message']
    ordering_fields = ['created_at']
    permission_classes = [IsAuthenticated, role_required(roles.ADMIN, roles.CONTENT_MANAGER)]

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAuthenticated(), IsAdminOrAbove()]
        return super().get_permissions()

    @extend_schema(tags=['فرم‌ها'], summary='علامت‌گذاری به‌عنوان خوانده‌شده')
    @action(detail=True, methods=['post'], url_path='mark-read')
    def mark_read(self, request, pk=None):
        message = self.get_object()
        message.is_read = True
        message.save(update_fields=['is_read'])
        return Response({'success': True})


# ============================================================
#  فرم‌های عمومی (بدون احراز هویت)
# ============================================================
class PublicRegistrationView(APIView):
    """
    فرم عمومی ثبت‌نام:
    POST /api/v1/public/forms/register/individual/  (فردی)
    POST /api/v1/public/forms/register/group/       (گروهی)
    POST /api/v1/public/forms/register/legal/       (حقوقی)
    پاسخ شامل شماره پیگیری یکتا است.
    """
    permission_classes = [AllowAny]
    throttle_classes = [FormSubmitThrottle]
    throttle_scope = 'form_submit'
    form_code = None  # در subclass تعیین می‌شود

    def get_schema_request_serializer(self):
        return get_registration_serializer_class(self.form_code)

    @extend_schema(tags=['فرم‌های عمومی'], summary='ارسال فرم ثبت‌نام')
    def post(self, request):
        form = FormDefinition.objects.filter(code=self.form_code, is_active=True).first()
        if not form:
            return Response({'success': False, 'message': 'فرم در دسترس نیست.'},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        serializer_class = get_registration_serializer_class(self.form_code)
        serializer = serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        submission = create_submission(form, serializer.validated_data, request)
        return Response({
            'success': True,
            'message': form.success_message or 'درخواست شما با موفقیت ثبت شد.',
            'tracking_code': submission.tracking_code,
            'submitted_at': submission.created_at,
        }, status=status.HTTP_201_CREATED)


class PublicIndividualRegistrationView(PublicRegistrationView):
    form_code = 'individual'

    @extend_schema(request=get_registration_serializer_class('individual'),
                   responses=None, tags=['فرم‌های عمومی'], summary='ثبت‌نام فردی')
    def post(self, request):
        return super().post(request)


class PublicGroupRegistrationView(PublicRegistrationView):
    form_code = 'group'

    @extend_schema(request=get_registration_serializer_class('group'),
                   responses=None, tags=['فرم‌های عمومی'], summary='ثبت‌نام گروهی')
    def post(self, request):
        return super().post(request)


class PublicLegalRegistrationView(PublicRegistrationView):
    form_code = 'legal'

    @extend_schema(request=get_registration_serializer_class('legal'),
                   responses=None, tags=['فرم‌های عمومی'], summary='ثبت‌نام حقوقی')
    def post(self, request):
        return super().post(request)


class PublicTrackingView(APIView):
    """پیگیری وضعیت درخواست با شماره پیگیری"""
    permission_classes = [AllowAny]
    throttle_classes = [PublicReadThrottle, FormSubmitThrottle]
    throttle_scope = 'public_read'

    @extend_schema(tags=['فرم‌های عمومی'], summary='پیگیری درخواست با شماره پیگیری')
    def get(self, request, tracking_code):
        submission = FormSubmission.objects.filter(tracking_code=tracking_code).select_related('form').first()
        if not submission:
            return Response({'success': False, 'message': 'شماره پیگیری یافت نشد.'},
                            status=status.HTTP_404_NOT_FOUND)
        return Response({
            'tracking_code': submission.tracking_code,
            'form_name': submission.form.name,
            'form_type': submission.form.get_form_type_display(),
            'status': submission.status,
            'status_label': submission.get_status_display(),
            'submitted_at': submission.created_at,
            'reviewed_at': submission.reviewed_at,
        })


class PublicContactView(APIView):
    """فرم عمومی تماس با ما"""
    permission_classes = [AllowAny]
    throttle_classes = [FormSubmitThrottle]
    throttle_scope = 'form_submit'

    @extend_schema(request=ContactMessageSerializer, tags=['فرم‌های عمومی'], summary='ارسال پیام تماس')
    def post(self, request):
        serializer = ContactMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = serializer.save(ip_address=get_client_ip(request) or None)
        log_activity(request, 'create', model_name='ContactMessage',
                     object_id=str(message.pk), object_repr=message.subject)
        return Response({'success': True, 'message': 'پیام شما ثبت شد؛ به‌زودی پاسخ داده می‌شود.'},
                        status=status.HTTP_201_CREATED)


class PublicFormFileUploadView(APIView):
    """
    آپلود فایل پیوست فرم‌های عمومی (رزومه فردی / مدارک حقوقی) — بدون احراز هویت.
    امنیت: اعتبارسنجی کامل فایل (MIME واقعی، پسوند، حجم) + محدودیت نوع سند/تصویر +
    ذخیره به‌صورت غیرعمومی (فقط از طریق API احرازهویت‌شده قابل دریافت است) + throttle سختگیرانه.
    خروجی: شناسه فایل برای فیلدهای resume_media / license_media فرم ثبت‌نام.
    """
    permission_classes = [AllowAny]
    throttle_classes = [FormSubmitThrottle]
    throttle_scope = 'form_submit'
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(tags=['فرم‌های عمومی'], summary='آپلود فایل پیوست فرم (رزومه/مدارک)')
    def post(self, request):
        uploaded = request.FILES.get('file')
        if not uploaded:
            return Response({'success': False, 'message': 'فایلی ارسال نشده است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        from core.file_security import validate_uploaded_file
        try:
            info = validate_uploaded_file(uploaded)
        except Exception as exc:
            detail = getattr(exc, 'detail', None) or getattr(exc, 'messages', None) or str(exc)
            return Response({'success': False, 'message': detail},
                            status=status.HTTP_400_BAD_REQUEST)
        if info['media_type'] not in ('document', 'image'):
            return Response({'success': False,
                             'message': 'فقط فایل سند (PDF/Office/...) یا تصویر مجاز است.'},
                            status=status.HTTP_400_BAD_REQUEST)

        from media_library.models import MediaCategory, MediaFile
        category, _ = MediaCategory.objects.get_or_create(
            slug='form-attachments', defaults={'name': 'پیوست‌های فرم ثبت‌نام'})
        media = MediaFile.objects.create(
            file=uploaded,
            original_filename=(uploaded.name or 'file')[:255],
            title=(uploaded.name or 'فایل پیوست فرم')[:255],
            media_type=info['media_type'], mime_type=info['mime'], file_size=info['size'],
            width=info.get('width'), height=info.get('height'),
            category=category, is_public=False,
        )
        log_activity(request, 'media_upload', model_name='MediaFile',
                     object_id=str(media.pk), object_repr=str(media),
                     extra={'public_form_upload': True})
        return Response({
            'success': True,
            'message': 'فایل با موفقیت بارگذاری شد.',
            'media_id': media.pk,
            'file_name': media.original_filename,
        }, status=status.HTTP_201_CREATED)
