"""سرویس‌های فرم: ایجاد درخواست با شماره پیگیری یکتا"""
from forms.models import FormSubmission
from core.utils import generate_tracking_code, get_client_ip, get_client_user_agent

FORM_SERIALIZERS = {
    'individual': 'forms.serializers.IndividualRegistrationSerializer',
    'group': 'forms.serializers.GroupRegistrationSerializer',
    'legal': 'forms.serializers.LegalRegistrationSerializer',
}


def get_registration_serializer_class(form_code):
    import importlib
    path = FORM_SERIALIZERS.get(form_code)
    if not path:
        return None
    module_path, class_name = path.rsplit('.', 1)
    module = importlib.import_module(module_path)
    return getattr(module, class_name)


def create_submission(form, validated_data, request):
    """ثبت درخواست با شماره پیگیری یکتا + ثبت IP و مرورگر"""
    tracking_code = generate_tracking_code(prefix='REG')
    while FormSubmission.objects.filter(tracking_code=tracking_code).exists():
        tracking_code = generate_tracking_code(prefix='REG')
    submission = FormSubmission.objects.create(
        form=form,
        tracking_code=tracking_code,
        data=validated_data,
        ip_address=get_client_ip(request) or None,
        user_agent=get_client_user_agent(request),
    )
    return submission
