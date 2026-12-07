"""
سریالایزرهای فرم‌ها — اعتبارسنجی اختصاصی سه نوع ثبت‌نام:
فردی / گروهی / حقوقی
"""
import re

from rest_framework import serializers

from core.validators import validate_economic_code, validate_iranian_mobile, validate_national_id
from forms.models import ContactMessage, FormDefinition, FormSubmission

EDUCATION_CHOICES = [
    'diploma', 'associate', 'bachelor', 'master', 'phd',
]
EDUCATION_LABELS = {
    'diploma': 'دیپلم', 'associate': 'کاردانی', 'bachelor': 'کارشناسی',
    'master': 'کارشناسی ارشد', 'phd': 'دکتری',
}


def _validate_terms(value):
    if not value:
        raise serializers.ValidationError('پذیرش قوانین مسابقه الزامی است.')
    return value


def _validate_email_not_empty(value):
    if not value:
        raise serializers.ValidationError('ایمیل الزامی است.')
    return value.lower()


def _validate_mobile(value):
    return validate_iranian_mobile(value)


def _validate_portfolio_url(value):
    if value and not re.match(r'^https?://', str(value)):
        raise serializers.ValidationError('لینک نمونه‌کار باید با http:// یا https:// شروع شود.')
    return value


def _validate_birth_date(value):
    """تاریخ تولد بین ۱۳۰۰ تا ۱۳۹۰ شمسی (به میلادی معادل حدود ۱۹۲۱ تا ۲۰۱۱)"""
    import datetime
    if value:
        if value.year < 1921 or value.year > 2011:
            raise serializers.ValidationError('سال تولد باید بین ۱۳۰۰ تا ۱۳۹۰ شمسی باشد.')
    return value


class IndividualRegistrationSerializer(serializers.Serializer):
    """
    فرم ثبت‌نام فردی — شرکت‌کننده حقیقی مسابقه
    """
    first_name = serializers.CharField(max_length=100, label='نام')
    last_name = serializers.CharField(max_length=100, label='نام خانوادگی')
    national_id = serializers.CharField(max_length=10, label='کد ملی',
                                        validators=[validate_national_id])
    birth_date = serializers.DateField(label='تاریخ تولد', required=False, allow_null=True,
                                       validators=[_validate_birth_date])
    gender = serializers.ChoiceField(choices=[('male', 'مرد'), ('female', 'زن')], label='جنسیت',
                                     required=False, allow_null=True, allow_blank=True)
    phone = serializers.CharField(label='موبایل', validators=[_validate_mobile])
    email = serializers.EmailField(label='ایمیل', validators=[_validate_email_not_empty])
    education = serializers.ChoiceField(choices=EDUCATION_CHOICES, label='مدرک تحصیلی')
    field_of_study = serializers.CharField(max_length=150, label='رشته تحصیلی', required=False,
                                           allow_blank=True)
    graduation_year = serializers.IntegerField(label='سال فارغ‌التحصیلی', required=False,
                                               allow_null=True,
                                               min_value=1330, max_value=1450)
    city = serializers.CharField(max_length=100, label='شهر')
    address = serializers.CharField(max_length=500, label='آدرس', required=False, allow_blank=True)
    portfolio_url = serializers.URLField(label='لینک نمونه‌کار (پورتفولیو)', required=False,
                                         allow_blank=True, validators=[_validate_portfolio_url])
    motivation = serializers.CharField(max_length=2000, label='دلیل شرکت در مسابقه',
                                       required=False, allow_blank=True)
    resume_media = serializers.IntegerField(label='شناسه فایل رزومه (کتابخانه رسانه)',
                                            required=False, allow_null=True, min_value=1)
    terms_accepted = serializers.BooleanField(label='پذیرش قوانین')

    def validate_terms_accepted(self, value):
        return _validate_terms(value)

    def validate_resume_media(self, value):
        if value:
            from media_library.models import MediaFile
            media = MediaFile.objects.filter(pk=value).first()
            if not media:
                raise serializers.ValidationError('فایل رزومه یافت نشد.')
            if media.media_type not in ('document', 'image'):
                raise serializers.ValidationError('رزومه باید فایل سند یا تصویر باشد.')
            return value
        return value


class GroupMemberSerializer(serializers.Serializer):
    """اعضای تیم در ثبت‌نام گروهی"""
    first_name = serializers.CharField(max_length=100, label='نام عضو')
    last_name = serializers.CharField(max_length=100, label='نام خانوادگی عضو')
    national_id = serializers.CharField(max_length=10, label='کد ملی عضو',
                                        validators=[validate_national_id])
    phone = serializers.CharField(label='موبایل عضو', validators=[_validate_mobile])
    email = serializers.EmailField(label='ایمیل عضو', required=False, allow_blank=True)
    education = serializers.ChoiceField(choices=EDUCATION_CHOICES, label='مدرک تحصیلی')


class GroupRegistrationSerializer(serializers.Serializer):
    """
    فرم ثبت‌نام گروهی — تیم ۲ تا ۵ نفره (سرگروه + اعضا)
    """
    team_name = serializers.CharField(max_length=150, label='نام تیم')
    leader = GroupMemberSerializer(label='اطلاعات سرگروه')
    members = GroupMemberSerializer(many=True, label='اعضای تیم',
                                    help_text='۱ تا ۴ نفر در کنار سرگروه')
    contact_email = serializers.EmailField(label='ایمیل ارتباطی تیم', validators=[_validate_email_not_empty])
    contact_phone = serializers.CharField(label='موبایل ارتباطی', validators=[_validate_mobile])
    city = serializers.CharField(max_length=100, label='شهر سرگروه/تیم')
    portfolio_url = serializers.URLField(label='لینک نمونه‌کار تیم', required=False,
                                         allow_blank=True, validators=[_validate_portfolio_url])
    team_description = serializers.CharField(max_length=2000, label='معرفی کوتاه تیم',
                                             required=False, allow_blank=True)
    terms_accepted = serializers.BooleanField(label='پذیرش قوانین')

    def validate_terms_accepted(self, value):
        return _validate_terms(value)

    def validate(self, data):
        members = data.get('members') or []
        if not (1 <= len(members) <= 4):
            raise serializers.ValidationError(
                {'members': 'تعداد اعضا باید بین ۱ تا ۴ نفر باشد (تیم نهایی: ۲ تا ۵ نفر با سرگروه).'})
        leader = data.get('leader') or {}
        all_ids = [leader.get('national_id')] + [m.get('national_id') for m in members]
        all_ids = [i for i in all_ids if i]
        if len(all_ids) != len(set(all_ids)):
            raise serializers.ValidationError(
                {'members': 'کد ملی اعضا و سرگروه نباید تکراری باشد.'})
        return data


def _require_digits(value, field_label):
    """اعتبارسنجی عددی بودن (شماره ثبت و موارد مشابه)"""
    if not str(value).strip().isdigit():
        raise serializers.ValidationError(f'{field_label} باید فقط شامل ارقام باشد.')
    return value


def _validate_registration_number(value):
    return _require_digits(value, 'شماره ثبت')


class LegalRegistrationSerializer(serializers.Serializer):
    """
    فرم ثبت‌نام حقوقی — شرکت‌ها و دفاتر معماری
    """
    company_name = serializers.CharField(max_length=200, label='نام شرکت/دفتر')
    registration_number = serializers.CharField(label='شماره ثبت',
                                                validators=[_validate_registration_number])
    economic_code = serializers.CharField(label='شناسه ملی (۱۱ رقم) یا شناسه اقتصادی (۱۲ رقم)',
                                          validators=[validate_economic_code])
    representative_name = serializers.CharField(max_length=150, label='نام نماینده قانونی')
    representative_national_id = serializers.CharField(max_length=10, label='کد ملی نماینده',
                                                       validators=[validate_national_id])
    representative_position = serializers.CharField(max_length=150, label='سمت نماینده',
                                                    required=False, allow_blank=True)
    company_phone = serializers.CharField(label='تلفن شرکت', validators=[_validate_mobile])
    company_email = serializers.EmailField(label='ایمیل شرکت', validators=[_validate_email_not_empty])
    website = serializers.URLField(label='وبسایت', required=False, allow_blank=True)
    company_address = serializers.CharField(max_length=500, label='آدرس دفتر مرکزی')
    license_media = serializers.IntegerField(label='شناسه فایل پروانه/مدارک (کتابخانه رسانه)',
                                             required=False, allow_null=True, min_value=1)
    field_of_activity = serializers.CharField(max_length=300, label='زمینه فعالیت',
                                              required=False, allow_blank=True)
    terms_accepted = serializers.BooleanField(label='پذیرش قوانین')

    def validate_terms_accepted(self, value):
        return _validate_terms(value)

    def validate_license_media(self, value):
        if value:
            from media_library.models import MediaFile
            media = MediaFile.objects.filter(pk=value).first()
            if not media:
                raise serializers.ValidationError('فایل مدارک یافت نشد.')
            if media.media_type not in ('document', 'image'):
                raise serializers.ValidationError('فایل مدارک باید سند یا تصویر باشد.')
            return value
        return value


class FormDefinitionSerializer(serializers.ModelSerializer):
    submissions_count = serializers.SerializerMethodField()

    class Meta:
        model = FormDefinition
        fields = ['id', 'name', 'code', 'form_type', 'description', 'is_active',
                  'success_message', 'submissions_count', 'created_at', 'updated_at']

    def get_submissions_count(self, obj):
        return obj.submissions.count()


class FormSubmissionListSerializer(serializers.ModelSerializer):
    form_name = serializers.CharField(source='form.name', read_only=True)
    form_code = serializers.CharField(source='form.code', read_only=True)
    form_type_label = serializers.CharField(source='form.get_form_type_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    reviewer_name = serializers.CharField(source='reviewed_by.username', read_only=True, default=None)
    # فیلدهای پرکاربرد برای نمایش سریع لیست
    main_name = serializers.SerializerMethodField()

    class Meta:
        model = FormSubmission
        fields = ['id', 'tracking_code', 'form', 'form_name', 'form_code', 'form_type_label',
                  'status', 'status_label', 'main_name', 'reviewed_at', 'reviewer_name',
                  'admin_note', 'ip_address', 'created_at']

    def get_main_name(self, obj):
        data = obj.data or {}
        if 'first_name' in data:
            return f"{data.get('first_name', '')} {data.get('last_name', '')}".strip()
        if 'team_name' in data:
            return data['team_name']
        if 'company_name' in data:
            return data['company_name']
        return ''


class FormSubmissionDetailSerializer(FormSubmissionListSerializer):
    data = serializers.JSONField()

    class Meta(FormSubmissionListSerializer.Meta):
        fields = FormSubmissionListSerializer.Meta.fields + ['data', 'user_agent', 'updated_at']


class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ['id', 'name', 'email', 'phone', 'subject', 'message', 'is_read',
                  'ip_address', 'created_at']
        read_only_fields = ['is_read', 'ip_address', 'id', 'created_at']

    def validate_message(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError('متن پیام باید حداقل ۱۰ کاراکتر باشد.')
        return value
