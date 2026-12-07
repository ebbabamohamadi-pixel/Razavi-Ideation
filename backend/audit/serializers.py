"""ویوهای تاریخچه تغییرات + سریالایزر"""
from rest_framework import serializers

from audit.models import ActivityLog


class ActivityLogSerializer(serializers.ModelSerializer):
    action_label = serializers.CharField(source='get_action_display', read_only=True)
    user_display = serializers.CharField(read_only=True)

    class Meta:
        model = ActivityLog
        fields = ['id', 'user', 'username_snapshot', 'user_display', 'action', 'action_label',
                  'model_name', 'object_id', 'object_repr', 'changes', 'ip_address',
                  'user_agent', 'created_at']
