"""URLهای اصلی پروژه"""
from pathlib import Path

from django.conf import settings
from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path
from django.views import View
from drf_spectacular.views import (SpectacularAPIView, SpectacularRedocView,
                                   SpectacularSwaggerView)
from rest_framework.views import APIView

from core.views import AdminDashboardView, ExportSiteDataView


class APIRootView(APIView):
    """فهرست اصلی API"""
    permission_classes = []

    def get(self, request):
        from rest_framework.response import Response
        return Response({
            'name': 'Minab Memorial CMS API',
            'version': '1.0.0',
            'docs': request.build_absolute_uri('/api/schema/swagger-ui/'),
            'schema': request.build_absolute_uri('/api/schema/'),
            'public_site_bundle': request.build_absolute_uri('/api/v1/web/home/'),
        })


class FrontendAppView(View):
    """
    سرو اپلیکیشن فرانت‌اند (index.html) — هم‌مبدأ با API تا بدون CORS کار کند.
    مسیر پوشه فرانت‌اند با FRONTEND_DIR قابل تنظیم است.
    """
    def get(self, request):
        index = Path(settings.FRONTEND_DIR) / 'index.html'
        if not index.exists():
            return HttpResponse(
                '<h1 dir="rtl">فایل فرانت‌اند یافت نشد — FRONTEND_DIR را بررسی کنید.</h1>',
                status=404, content_type='text/html; charset=utf-8')
        try:
            html = index.read_text(encoding='utf-8')
        except OSError:
            return HttpResponse('<h1 dir="rtl">خطا در خواندن فایل فرانت‌اند.</h1>',
                                status=500, content_type='text/html; charset=utf-8')
        return HttpResponse(html, content_type='text/html; charset=utf-8')


urlpatterns = [
    # فرانت‌اند — صفحه اصلی سایت (اپ یکپارچه: سایت + پنل مدیریت)
    path('', FrontendAppView.as_view(), name='frontend-app'),

    # پنل مدیریت Django (ابزار داخلی)
    path('admin/', admin.site.urls),

    # مستندات API
    path('api/schema/', SpectacularAPIView.as_view(), name='api-schema'),
    path('api/schema/swagger-ui/', SpectacularSwaggerView.as_view(url_name='api-schema'),
         name='api-swagger-ui'),
    path('api/schema/redoc/', SpectacularRedocView.as_view(url_name='api-schema'),
         name='api-redoc'),

    # API نسخه ۱
    path('api/v1/', APIRootView.as_view(), name='api-root'),
    path('api/v1/dashboard/', AdminDashboardView.as_view(), name='admin-dashboard'),
    path('api/v1/export/site/', ExportSiteDataView.as_view(), name='export-site'),
    path('api/v1/', include('config.api')),
    path('api/v1/', include('cms.urls')),            # web/home/ و web/pages/{slug}/
    path('api/v1/', include('sliders.urls')),        # web/slider/{code}/
    path('api/v1/', include('navigation.urls')),     # web/navigation/{code}/
    path('api/v1/', include('settings_app.urls')),   # web/settings/
    path('api/v1/', include('forms.urls')),          # public/forms/... و public/contact/
]

# سرو فایل‌های رسانه در حالت توسعه (در production توسط nginx انجام می‌شود)
if settings.DEBUG:
    from django.views.static import serve
    from django.urls import re_path
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
        re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.STATIC_ROOT}),
    ]
