"""ثبت مدل‌های اسلایدشو در Django Admin"""
from django.contrib import admin

from sliders.models import SliderGroup, Slide


@admin.register(SliderGroup)
class SliderGroupAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'is_active', 'sort_order']


@admin.register(Slide)
class SlideAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'group', 'badge', 'sort_order', 'is_active']
    list_filter = ['group', 'is_active', 'transition_type']
    search_fields = ['badge', 'title', 'subtitle']
