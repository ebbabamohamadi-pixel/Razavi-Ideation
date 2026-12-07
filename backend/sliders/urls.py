"""URLهای عمومی اسلایدشو"""
from django.urls import path

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.throttling import PublicReadThrottle


class PublicSliderView(APIView):
    """اسلایدهای فعال یک گروه اسلایدشو (پیش‌فرض: hero)"""
    permission_classes = [AllowAny]
    throttle_classes = [PublicReadThrottle]
    throttle_scope = 'public_read'

    @extend_schema(tags=['API عمومی'], summary='اسلایدهای عمومی')
    def get(self, request, code='hero'):
        from sliders.views import slides_for_frontend
        return Response({'group': code, 'slides': slides_for_frontend(request, code)})


urlpatterns = [
    path('web/slider/<str:code>/', PublicSliderView.as_view(), name='public-slider'),
    path('web/slider/', PublicSliderView.as_view(), name='public-slider-default'),
]
