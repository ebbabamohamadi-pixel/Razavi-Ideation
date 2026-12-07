"""سریالایزرهای کاربران و احراز هویت"""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from accounts.models import LoginAttempt
from core import roles
from core.utils import build_absolute_file_url

User = get_user_model()


class AvatarFieldMixin(serializers.Serializer):
    def _avatar_url(self, obj):
        if getattr(obj, 'avatar', None):
            return build_absolute_file_url(self.context.get('request'), obj.avatar.file)
        return None


class UserListSerializer(AvatarFieldMixin, serializers.ModelSerializer):
    role_label = serializers.CharField(source='get_role_display', read_only=True)
    full_name = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'full_name',
                  'role', 'role_label', 'is_active', 'avatar_url', 'date_joined', 'last_login']

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username

    def get_avatar_url(self, obj):
        return self._avatar_url(obj)


class UserDetailSerializer(UserListSerializer):
    last_login_ip = serializers.CharField(read_only=True)
    phone = serializers.CharField(read_only=True)

    class Meta(UserListSerializer.Meta):
        fields = UserListSerializer.Meta.fields + ['phone', 'last_login_ip', 'is_staff', 'is_superuser']


class UserCreateUpdateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'},
                                     label=_('رمز عبور'))
    role_label = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'phone',
                  'role', 'role_label', 'is_active', 'password']
        read_only_fields = ['id', 'role_label']

    def validate_username(self, value):
        value = value.strip().lower()
        import re
        if not re.match(r'^[\w.+-]+$', value):
            raise serializers.ValidationError(
                _('نام کاربری فقط می‌تواند شامل حروف لاتین، اعداد و نقطه/خط تیره باشد.'))
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_role(self, value):
        request = self.context.get('request')
        if request and request.user.is_authenticated and not request.user.is_super_admin:
            # مدیر معمولی نمی‌تواند کاربر مدیر یا مدیر ارشد بسازد/تغییر دهد
            if value in (roles.SUPER_ADMIN, roles.ADMIN):
                raise serializers.ValidationError(
                    _('ایجاد یا تعیین نقش «مدیر» و «مدیر ارشد» فقط توسط مدیر ارشد سیستم امکان‌پذیر است.'))
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class ProfileUpdateSerializer(serializers.ModelSerializer):
    """ویرایش پروفایل توسط خود کاربر — نقش و دسترسی قابل تغییر نیست"""
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'avatar', 'avatar_url']
        read_only_fields = ['avatar_url']

    def get_avatar_url(self, obj):
        if obj.avatar:
            return build_absolute_file_url(self.context.get('request'), obj.avatar.file)
        return None


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True, label=_('رمز عبور فعلی'))
    new_password = serializers.CharField(write_only=True, label=_('رمز عبور جدید'))
    confirm_new_password = serializers.CharField(write_only=True, label=_('تکرار رمز عبور جدید'))

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError(_('رمز عبور فعلی اشتباه است.'))
        return value

    def validate(self, data):
        if data['new_password'] != data['confirm_new_password']:
            raise serializers.ValidationError({'confirm_new_password': _('تکرار رمز عبور مطابقت ندارد.')})
        if data['old_password'] == data['new_password']:
            raise serializers.ValidationError({'new_password': _('رمز جدید باید با رمز فعلی متفاوت باشد.')})
        validate_password(data['new_password'])
        return data


class PasswordResetRequestSerializer(serializers.Serializer):
    identifier = serializers.CharField(label=_('نام کاربری یا ایمیل'))

    def get_user(self):
        identifier = self.validated_data['identifier'].strip()
        User = get_user_model()
        return User.objects.filter(email__iexact=identifier, is_active=True).first() or \
               User.objects.filter(username__iexact=identifier, is_active=True).first()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uidb64 = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)
    confirm_new_password = serializers.CharField(write_only=True)

    def validate(self, data):
        if data['new_password'] != data['confirm_new_password']:
            raise serializers.ValidationError({'confirm_new_password': _('تکرار رمز عبور مطابقت ندارد.')})
        return data


class LoginAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginAttempt
        fields = ['id', 'username', 'ip_address', 'successful', 'user_agent', 'created_at']
