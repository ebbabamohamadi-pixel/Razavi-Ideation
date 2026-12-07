"""ثبت مدل‌های CMS در Django Admin"""
from django.contrib import admin

from cms.models import Page, Section, SectionItem


class SectionItemInline(admin.TabularInline):
    model = SectionItem
    extra = 0
    fields = ['title', 'subtitle', 'description', 'body_text', 'sort_order', 'is_active']


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ['title', 'slug', 'status', 'is_home', 'sort_order', 'sections_count', 'updated_at']
    list_filter = ['status', 'is_home']
    search_fields = ['title', 'slug', 'description']
    prepopulated_fields = {'slug': ('title',)}

    def sections_count(self, obj):
        return obj.sections.count()


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ['title', 'slug', 'page', 'section_type', 'sort_order', 'is_active']
    list_filter = ['section_type', 'is_active', 'page']
    search_fields = ['title', 'slug']
    inlines = [SectionItemInline]


@admin.register(SectionItem)
class SectionItemAdmin(admin.ModelAdmin):
    list_display = ['title', 'section', 'sort_order', 'is_active']
    list_filter = ['is_active', 'section__section_type']
    search_fields = ['title', 'description', 'body_text']
