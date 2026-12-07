"""سریالایزرهای اسلایدشو"""
from rest_framework import serializers

from core.utils import build_absolute_file_url
from sliders.models import SliderGroup, Slide


class SlideSerializer(serializers.ModelSerializer):
    group_code = serializers.CharField(source='group.code', read_only=True)
    image_desktop_url = serializers.SerializerMethodField()
    image_mobile_url = serializers.SerializerMethodField()
    video_url = serializers.SerializerMethodField()
    cover_image_url = serializers.SerializerMethodField()
    buttons = serializers.SerializerMethodField()

    class Meta:
        model = Slide
        fields = [
            'id', 'group', 'group_code', 'badge', 'title', 'subtitle', 'description',
            'image_desktop', 'image_desktop_url', 'image_mobile', 'image_mobile_url',
            'video', 'video_url', 'cover_image', 'cover_image_url', 'external_image_url',
            'button1_text', 'button1_link', 'button1_style',
            'button2_text', 'button2_link', 'button2_style', 'extra_buttons', 'buttons',
            'transition_type', 'display_duration', 'sort_order', 'is_active',
            'created_at', 'updated_at',
        ]

    def _media(self, obj, field):
        media = getattr(obj, field, None)
        return build_absolute_file_url(self.context.get('request'), media.file) if media else None

    def get_image_desktop_url(self, obj):
        return self._media(obj, 'image_desktop')

    def get_image_mobile_url(self, obj):
        return self._media(obj, 'image_mobile')

    def get_video_url(self, obj):
        return self._media(obj, 'video')

    def get_cover_image_url(self, obj):
        return self._media(obj, 'cover_image')

    def get_buttons(self, obj):
        """خروجی دکمه‌ها دقیقاً در فرمت فرانت‌اند: [{text, link, type}]"""
        buttons = []
        if obj.button1_text:
            buttons.append({'text': obj.button1_text, 'link': obj.button1_link, 'type': obj.button1_style})
        if obj.button2_text:
            buttons.append({'text': obj.button2_text, 'link': obj.button2_link, 'type': obj.button2_style})
        extra = obj.extra_buttons or []
        for b in extra:
            if isinstance(b, dict) and b.get('text'):
                buttons.append({'text': b['text'], 'link': b.get('link', '#'), 'type': b.get('type', 'primary')})
        return buttons


class SliderGroupSerializer(serializers.ModelSerializer):
    slides_count = serializers.SerializerMethodField()

    class Meta:
        model = SliderGroup
        fields = ['id', 'name', 'code', 'description', 'is_active', 'sort_order', 'slides_count']

    def get_slides_count(self, obj):
        return obj.slides.count()
