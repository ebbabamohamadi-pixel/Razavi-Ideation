from django.apps import AppConfig


class SlidersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'sliders'
    verbose_name = 'اسلایدشو'

    def ready(self):
        from media_library.services import register_json_media_field
        from sliders.models import Slide
        register_json_media_field(Slide, 'extra_buttons')
