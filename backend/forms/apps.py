from django.apps import AppConfig


class FormsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'forms'
    verbose_name = 'فرم‌های سایت'

    def ready(self):
        from forms.models import FormSubmission
        from media_library.services import register_json_media_field
        register_json_media_field(FormSubmission, 'data')
