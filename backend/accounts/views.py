"""ویوهای احراز هویت و مدیریت کاربران"""
import base64

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenRefreshView

from accounts import serializers as account_serializers
from accounts.services import (blacklist_all_user_tokens, is_login_locked,
                               record_login_attempt)
from audit.services import log_activity
from core import roles
from core.mixins import AuditLogMixin
from core.permissions import IsAdminOrAbove, RolePermission
from core.throttling import AuthThrottle
from core.utils import get_client_ip, get_client_user_agent

User = get_user_model()


# ============================================================
#  ورود / خروج / پروفایل
# ============================================================
class LoginView(APIView):
    """
    ورود مدیر به پنل با JWT.
    پس از ۵ تلاش ناموفق، حساب به مدت ۱۵ دقیقه قفل می‌شود.
    """
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]
    throttle_scope = 'auth'

    @extend_schema(request={'type': 'object', 'properties': {
        'username': {'type': 'string'}, 'password': {'type': 'string'}}},
        tags=['احراز هویت'], summary='ورود به پنل مدیریت')
    def post(self, request):
        username = (request.data.get('username') or '').strip()
        password = request.data.get('password') or ''
        if not username or not password:
            return Response(
                {'success': False, 'message': 'نام کاربری و رمز عبور الزامی است.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ip = get_client_ip(request)
        locked, remaining, attempts = is_login_locked(username, ip)
        if locked:
            return Response(
                {'success': False,
                 'message': f'به دلیل تلاش‌های ناموفق زیاد، این حساب موقتاً قفل شده است. '
                            f'حدود {max(1, remaining // 60)} دقیقه دیگر دوباره تلاش کنید.',
                 'errors': {'locked': True, 'remaining_seconds': remaining, 'failed_attempts': attempts}},
                status=status.HTTP_423_LOCKED,
            )

        user = User.objects.filter(username__iexact=username).first()
        if user and user.is_active and user.check_password(password):
            from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
            token = TokenObtainPairSerializer.get_token(user)
            user.last_login_ip = ip or None
            user.save(update_fields=['last_login_ip'])
            record_login_attempt(username, ip, get_client_user_agent(request), successful=True)
            log_activity(request, 'login', extra={'username': username}, user=user)

            return Response({
                'success': True,
                'access': str(token.access_token),
                'refresh': str(token),
                'user': account_serializers.UserDetailSerializer(user, context={'request': request}).data,
            }, status=status.HTTP_200_OK)

        record_login_attempt(username, ip, get_client_user_agent(request), successful=False)
        return Response(
            {'success': False, 'message': 'نام کاربری یا رمز عبور اشتباه است.',
             'errors': {'remaining_attempts': settings.LOGIN_MAX_FAILED_ATTEMPTS - attempts - 1}},
            status=status.HTTP_401_UNAUTHORIZED,
        )


class LogoutView(APIView):
    """خروج از حساب — باطل کردن refresh token"""
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=['احراز هویت'], summary='خروج از حساب')
    def post(self, request):
        refresh = request.data.get('refresh')
        if not refresh:
            return Response({'success': False, 'message': 'توکن refresh الزامی است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            from rest_framework_simplejwt.tokens import RefreshToken
            RefreshToken(refresh).blacklist()
        except Exception:
            return Response({'success': False, 'message': 'توکن نامعتبر است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        log_activity(request, 'logout')
        return Response({'success': True, 'message': 'با موفقیت خارج شدید.'}, status=status.HTTP_200_OK)


class TokenRefreshAPIView(TokenRefreshView):
    """تمدید access token با refresh token — توکن بلاک‌لیست → 401"""
    throttle_classes = [AuthThrottle]
    throttle_scope = 'auth'


class MeView(APIView):
    """پروفایل کاربر لاگین‌شده — مشاهده و ویرایش"""
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=account_serializers.UserDetailSerializer, tags=['احراز هویت'], summary='مشاهده پروفایل')
    def get(self, request):
        return Response(account_serializers.UserDetailSerializer(request.user, context={'request': request}).data)

    @extend_schema(request=account_serializers.ProfileUpdateSerializer, tags=['احراز هویت'], summary='ویرایش پروفایل')
    def patch(self, request):
        serializer = account_serializers.ProfileUpdateSerializer(
            request.user, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_activity(request, 'update', model_name='User', object_id=str(request.user.pk),
                     object_repr='پروفایل کاربر')
        return Response(account_serializers.UserDetailSerializer(request.user, context={'request': request}).data)


class ChangePasswordView(APIView):
    """تغییر رمز عبور — همه نشست‌های دیگر باطل می‌شوند"""
    permission_classes = [IsAuthenticated]
    throttle_classes = [AuthThrottle]
    throttle_scope = 'auth'

    @extend_schema(request=account_serializers.ChangePasswordSerializer, tags=['احراز هویت'], summary='تغییر رمز عبور')
    def post(self, request):
        serializer = account_serializers.ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        blacklist_all_user_tokens(request.user)  # خروج از همه نشست‌ها
        log_activity(request, 'password_change')
        return Response({'success': True, 'message': 'رمز عبور با موفقیت تغییر کرد؛ لطفاً دوباره وارد شوید.'})


# ============================================================
#  بازیابی رمز عبور
# ============================================================
class PasswordResetRequestView(APIView):
    """درخواست بازیابی رمز — لینک بازنشانی به ایمیل ارسال می‌شود"""
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]
    throttle_scope = 'auth'

    @extend_schema(request=account_serializers.PasswordResetRequestSerializer, tags=['احراز هویت'],
                   summary='درخواست بازیابی رمز عبور')
    def post(self, request):
        serializer = account_serializers.PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.get_user()
        # پیام عمومی برای جلوگیری از افشای وجود حساب
        response_data = {'success': True,
                         'message': 'اگر حسابی با این مشخصات موجود باشد، لینک بازیابی ارسال می‌شود.'}
        if user:
            uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_link = f"{settings.FRONTEND_URL}/reset-password/?uid={uidb64}&token={token}"
            try:
                send_mail(
                    subject='بازیابی رمز عبور — پنل مدیریت گلزار شهدای میناب',
                    message=f'برای بازیابی رمز عبور روی لینک زیر کلیک کنید (اعتبار: ۱۵ دقیقه):\n{reset_link}',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email] if user.email else [settings.DEFAULT_FROM_EMAIL],
                    fail_silently=True,
                )
            except Exception:
                pass
            if settings.DEBUG:
                response_data['debug'] = {'uid': uidb64, 'token': token, 'reset_link': reset_link}
        return Response(response_data, status=status.HTTP_200_OK)


class PasswordResetConfirmView(APIView):
    """نهایی‌سازی بازیابی رمز با uid و token دریافتی از ایمیل"""
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]
    throttle_scope = 'auth'

    @extend_schema(request=account_serializers.PasswordResetConfirmSerializer, tags=['احراز هویت'],
                   summary='ثبت رمز عبور جدید')
    def post(self, request):
        serializer = account_serializers.PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            uid = force_str(urlsafe_base64_decode(serializer.validated_data['uidb64']))
            user = User.objects.get(pk=uid, is_active=True)
        except (User.DoesNotExist, ValueError, TypeError, UnicodeDecodeError):
            return Response({'success': False, 'message': 'لینک بازیابی نامعتبر است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        if not default_token_generator.check_token(user, serializer.validated_data['token']):
            return Response({'success': False, 'message': 'لینک بازیابی منقضی یا نامعتبر است.'},
                            status=status.HTTP_400_BAD_REQUEST)
        from django.contrib.auth.password_validation import validate_password
        from rest_framework.exceptions import ValidationError as DRFValidationError
        try:
            validate_password(serializer.validated_data['new_password'], user=user)
        except Exception as e:
            raise DRFValidationError({'new_password': list(e.messages) if hasattr(e, 'messages') else [str(e)]})
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        blacklist_all_user_tokens(user)
        log_activity(request, 'password_reset', model_name='User', object_id=str(user.pk), object_repr=user.username)
        return Response({'success': True, 'message': 'رمز عبور با موفقیت بازنشانی شد؛ اکنون می‌توانید وارد شوید.'})


# ============================================================
#  مدیریت کاربران (مدیران)
# ============================================================
class UserViewSet(AuditLogMixin, viewsets.ModelViewSet):
    """
    مدیریت کاربران (مدیر ارشد / مدیر):
    - لیست، ایجاد، ویرایش، حذف، فعال/غیرفعال کردن، تغییر نقش، بازنشانی رمز
    """
    queryset = User.objects.select_related('avatar').all()
    filterset_fields = ['role', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering_fields = ['date_joined', 'username', 'last_login']

    def get_permissions(self):
        if self.action in ('destroy',):
            return [IsAuthenticated(), RolePermission(allowed_roles=(roles.SUPER_ADMIN,))]
        return [IsAuthenticated(), IsAdminOrAbove()]

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return account_serializers.UserCreateUpdateSerializer
        if self.action == 'retrieve':
            return account_serializers.UserDetailSerializer
        return account_serializers.UserListSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if not user.is_super_admin:
            # مدیر معمولی فقط نقش‌های پایین‌تر را می‌بیند و مدیریت می‌کند
            lower_roles = [r for r in roles.ROLE_ORDER
                           if roles.ROLE_ORDER.index(r) > roles.ROLE_ORDER.index(user.role)]
            qs = qs.filter(role__in=lower_roles, is_superuser=False)
        return qs

    def _check_can_manage(self, target_user):
        user = self.request.user
        if target_user.is_super_admin and not user.is_super_admin:
            return False
        if target_user.role in (roles.SUPER_ADMIN, roles.ADMIN) and not user.is_super_admin:
            return False
        return True

    def perform_update(self, serializer):
        target = serializer.instance
        if not self._check_can_manage(target):
            self.permission_denied(self.request, message='مدیریت این کاربر فقط توسط مدیر ارشد سیستم مجاز است.')
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        if instance.is_super_admin:
            self.permission_denied(self.request, message='حذف مدیر ارشد سیستم مجاز نیست.')
        if instance == self.request.user:
            self.permission_denied(self.request, message='حذف حساب خودتان مجاز نیست.')
        super().perform_destroy(instance)

    @extend_schema(tags=['مدیریت کاربران'], summary='فعال‌سازی کاربر')
    @action(detail=True, methods=['post'], url_path='activate')
    def activate(self, request, pk=None):
        return self._toggle_active(request, True)

    @extend_schema(tags=['مدیریت کاربران'], summary='غیرفعال‌سازی کاربر')
    @action(detail=True, methods=['post'], url_path='deactivate')
    def deactivate(self, request, pk=None):
        return self._toggle_active(request, False)

    def _toggle_active(self, request, active):
        user = self.get_object()
        if not self._check_can_manage(user):
            return Response({'success': False, 'message': 'شما مجاز به مدیریت این کاربر نیستید.'},
                            status=status.HTTP_403_FORBIDDEN)
        if user == request.user and not active:
            return Response({'success': False, 'message': 'غیرفعال کردن حساب خودتان مجاز نیست.'},
                            status=status.HTTP_400_BAD_REQUEST)
        user.is_active = active
        user.save(update_fields=['is_active'])
        if not active:
            blacklist_all_user_tokens(user)  # اخراج همه نشست‌ها
        log_activity(request, 'status_change', model_name='User', object_id=str(user.pk),
                     object_repr=user.username, extra={'active': active})
        return Response({'success': True,
                         'message': 'کاربر فعال شد.' if active else 'کاربر غیرفعال شد و از همه نشست‌ها خارج شد.'})

    @extend_schema(tags=['مدیریت کاربران'], summary='بازنشانی رمز عبور توسط مدیر')
    @action(detail=True, methods=['post'], url_path='reset-password')
    def reset_password(self, request, pk=None):
        user = self.get_object()
        if not self._check_can_manage(user):
            return Response({'success': False, 'message': 'شما مجاز به مدیریت این کاربر نیستید.'},
                            status=status.HTTP_403_FORBIDDEN)
        new_password = request.data.get('password') or ''
        from django.contrib.auth.password_validation import validate_password
        try:
            validate_password(new_password, user=user)
        except Exception as e:
            return Response({'success': False, 'message': 'رمز عبور معتبر نیست.', 'errors': list(e.messages)},
                            status=status.HTTP_400_BAD_REQUEST)
        user.set_password(new_password)
        user.save()
        blacklist_all_user_tokens(user)
        log_activity(request, 'password_reset', model_name='User', object_id=str(user.pk), object_repr=user.username)
        return Response({'success': True, 'message': 'رمز عبور کاربر بازنشانی شد.'})

    @extend_schema(tags=['مدیریت کاربران'], summary='تاریخچه تلاش‌های ورود کاربر')
    @action(detail=True, methods=['get'], url_path='login-attempts')
    def login_attempts(self, request, pk=None):
        user = self.get_object()
        from accounts.models import LoginAttempt
        from accounts.serializers import LoginAttemptSerializer
        attempts = LoginAttempt.objects.filter(username__iexact=user.username)[:50]
        return Response(LoginAttemptSerializer(attempts, many=True).data)


class RolesView(APIView):
    """فهرست نقش‌ها و تعداد کاربران هر نقش"""
    permission_classes = [IsAuthenticated, IsAdminOrAbove]

    @extend_schema(tags=['مدیریت کاربران'], summary='فهرست نقش‌ها')
    def get(self, request):
        data = []
        for role_code, role_label in roles.ROLE_CHOICES:
            data.append({
                'code': role_code,
                'label': role_label,
                'users_count': User.objects.filter(role=role_code, is_active=True).count(),
            })
        return Response(data)
