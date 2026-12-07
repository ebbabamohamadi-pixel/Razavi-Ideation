"""URLهای عمومی منو"""
from django.urls import path

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.throttling import PublicReadThrottle


class PublicNavigationView(APIView):
    """منوی عمومی با کد (پیش‌فرض: main — منوی عمودی ثابت سایت)"""
    permission_classes = [AllowAny]
    throttle_classes = [PublicReadThrottle]
    throttle_scope = 'public_read'

    @extend_schema(tags=['API عمومی'], summary='منوی ناوبری عمومی')
    def get(self, request, code='main'):
        from navigation.views import menu_for_frontend
        return Response({'menu': code, 'items': menu_for_frontend(request, code)})


urlpatterns = [
    path('web/navigation/<str:code>/', PublicNavigationView.as_view(), name='public-navigation'),
    path('web/navigation/', PublicNavigationView.as_view(), name='public-navigation-default'),
]
