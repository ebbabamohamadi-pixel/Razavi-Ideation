"""سریالایزرهای کتابخانه رسانه"""
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from core.file_security import validate_uploaded_file
from core.utils import build_absolute_file_url
from media_library.models import MediaCategory, MediaFile


class MediaCategorySerializer(serializers.ModelSerializer):
    files_count = serializers.SerializerMethodField()

    class Meta:
        model = MediaCategory
        fields = ['id', 'name', 'slug', 'description', 'files_count', 'created_at', 'updated_at']

    def get_files_count(self, obj):
        return getattr(obj, '_files_count', obj.files.count())


class MediaFileSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()
    category_name = serializers.CharField(source='category.name', read_only=True, default=None)
    uploaded_by_name = serializers.CharField(source='uploaded_by.username', read_only=True, default=None)
    extension = serializers.CharField(source='file_extension', read_only=True)
    human_size = serializers.CharField(source='human_readable_size', read_only=True)
    is_in_use = serializers.SerializerMethodField()

    class Meta:
        model = MediaFile
        fields = [
            'id', 'title', 'alt_text', 'caption', 'description',
            'media_type', 'mime_type', 'file', 'file_url', 'thumbnail_url',
            'original_filename', 'extension', 'file_size', 'human_size',
            'width', 'height', 'checksum', 'category', 'category_name',
            'uploaded_by', 'uploaded_by_name', 'is_public', 'is_in_use',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'media_type', 'mime_type', 'file_size', 'width', 'height',
                            'checksum', 'thumbnail_url', 'is_in_use', 'created_at', 'updated_at']

    def get_file_url(self, obj):
        return build_absolute_file_url(self.context.get('request'), obj.file)

    def get_thumbnail_url(self, obj):
        return build_absolute_file_url(self.context.get('request'), obj.thumbnail)

    def get_is_in_use(self, obj):
        if not self.context.get('compute_usage'):
            return None
        from media_library.services import get_media_usages
        return bool(get_media_usages(obj))


class MediaUploadSerializer(serializers.ModelSerializer):
    """آپلود فایل با اعتبارسنجی امنیتی کامل"""

    class Meta:
        model = MediaFile
        fields = ['file', 'title', 'alt_text', 'caption', 'description', 'category', 'is_public']

    def validate_file(self, value):
        result = validate_uploaded_file(value)
        self._file_info = result
        return value

    def create(self, validated_data):
        uploaded = validated_data['file']
        info = getattr(self, '_file_info', {})
        instance = MediaFile(
            file=uploaded,
            original_filename=uploaded.name[:255],
            media_type=info.get('media_type', 'other'),
            mime_type=info.get('mime', ''),
            file_size=info.get('size', 0),
            width=info.get('width'),
            height=info.get('height'),
            **{k: v for k, v in validated_data.items() if k != 'file'},
        )
        if not instance.title:
            instance.title = instance.original_filename
        instance.save()
        # thumbnail و checksum بعد از ذخیره اولیه
        from media_library.services import compute_checksum, generate_thumbnail
        instance.checksum = compute_checksum(instance)
        generate_thumbnail(instance)
        instance.save(update_fields=['checksum'])
        return instance


class MediaFileUpdateSerializer(serializers.ModelSerializer):
    """ویرایش اطلاعات فایل (بدون تغییر خود فایل)"""

    class Meta:
        model = MediaFile
        fields = ['title', 'alt_text', 'caption', 'description', 'category', 'is_public']


class MediaUsageSerializer(serializers.Serializer):
    model = serializers.CharField()
    model_label = serializers.CharField()
    field = serializers.CharField()
    count = serializers.IntegerField()
    sample_object_ids = serializers.ListField(child=serializers.CharField())


class MediaStatsSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    by_type = serializers.DictField()
    total_size = serializers.IntegerField()
