from django.apps import AppConfig


class ContentConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'content'
    verbose_name = 'محتوای سایت'

    def ready(self):
        from content.models import GuideFile
        from media_library.services import register_json_media_field  # noqa — ثبت FKها خودکار است
