from django.apps import AppConfig


class CmsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'cms'
    verbose_name = 'مدیریت صفحات و سکشن‌ها'

    def ready(self):
        # ثبت فیلدهای JSON حاوی ارجاع رسانه (برای بررسی وابستگی فایل‌ها)
        from cms.models import Section, SectionItem
        from media_library.services import register_json_media_field
        register_json_media_field(Section, 'content')
        register_json_media_field(Section, 'settings')
        register_json_media_field(SectionItem, 'extra_data')
