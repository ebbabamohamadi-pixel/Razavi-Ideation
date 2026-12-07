"""ثبت مدل‌های فرم در Django Admin"""
from django.contrib import admin
from django.utils import timezone

from forms.models import ContactMessage, FormDefinition, FormSubmission


@admin.register(FormDefinition)
class FormDefinitionAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'form_type', 'is_active', 'submissions_count']
    list_filter = ['form_type', 'is_active']

    def submissions_count(self, obj):
        return obj.submissions.count()


@admin.register(FormSubmission)
class FormSubmissionAdmin(admin.ModelAdmin):
    list_display = ['tracking_code', 'form', 'status', 'reviewed_by', 'created_at']
    list_filter = ['form', 'status', 'created_at']
    search_fields = ['tracking_code', 'admin_note']
    readonly_fields = ['tracking_code', 'form', 'data', 'ip_address', 'user_agent', 'created_at']

    def has_add_permission(self, request):
        return False


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ['subject', 'name', 'email', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['name', 'email', 'subject', 'message']
