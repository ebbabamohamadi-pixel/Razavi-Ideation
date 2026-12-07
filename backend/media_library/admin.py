"""ثبت مدل‌های رسانه در Django Admin"""
from django.contrib import admin

from media_library.models import MediaCategory, MediaFile


@admin.register(MediaCategory)
class MediaCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'files_count']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}

    def files_count(self, obj):
        return obj.files.count()


@admin.register(MediaFile)
class MediaFileAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'media_type', 'file_size', 'category', 'uploaded_by', 'is_public', 'created_at']
    list_filter = ['media_type', 'category', 'is_public', 'created_at']
    search_fields = ['title', 'original_filename', 'alt_text']
    readonly_fields = ['media_type', 'mime_type', 'file_size', 'width', 'height', 'checksum', 'thumbnail']
