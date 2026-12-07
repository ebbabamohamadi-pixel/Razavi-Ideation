"""ویوهای تنظیمات سایت"""
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.services import log_activity
from core import roles
from core.permissions import role_required
from core.throttling import PublicReadThrottle
from settings_app.models import SiteSetting
from settings_app.serializers import SiteSettingSerializer, public_site_settings


class SiteSettingView(APIView):
    """
    تنظیمات عمومی سایت (Singleton):
    - GET: مشاهده (مدیران)
    - PUT/PATCH: بروزرسانی (مدیر ارشد + مدیر)
    """
    permission_classes = [IsAuthenticated, role_required(roles.ADMIN)]

    @extend_schema(responses=SiteSettingSerializer, tags=['تنظیمات'], summary='مشاهده تنظیمات سایت')
    def get(self, request):
        serializer = SiteSettingSerializer(SiteSetting.get_solo(), context={'request': request})
        return Response(serializer.data)

    @extend_schema(request=SiteSettingSerializer, tags=['تنظیمات'], summary='بروزرسانی تنظیمات سایت')
    def put(self, request):
        return self._update(request, partial=False)

    def patch(self, request):
        return self._update(request, partial=True)

    def _update(self, request, partial):
        setting = SiteSetting.get_solo()
        serializer = SiteSettingSerializer(setting, data=request.data, partial=partial,
                                           context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_activity(request, 'settings_update', model_name='SiteSetting',
                     object_id=str(setting.pk), object_repr=setting.site_name)
        return Response(serializer.data)


class PublicSiteSettingView(APIView):
    """تنظیمات عمومی سایت برای فرانت‌اند (نام سایت، رنگ‌ها، فوتر، CTA و ...)"""
    permission_classes = [AllowAny]
    throttle_classes = [PublicReadThrottle]
    throttle_scope = 'public_read'

    @extend_schema(tags=['API عمومی'], summary='تنظیمات عمومی سایت')
    def get(self, request):
        return Response(public_site_settings(request))
