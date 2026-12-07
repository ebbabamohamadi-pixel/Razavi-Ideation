"""ویوهای عمومی CMS — بدون احراز هویت، فقط محتوای منتشرشده"""
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from cms.models import Page
from cms.web_serializers import page_payload
from core.throttling import PublicReadThrottle


class PublicPageView(APIView):
    """دریافت یک صفحه منتشرشده با همه سکشن‌ها — برای کاربران عادی"""
    permission_classes = [AllowAny]
    throttle_classes = [PublicReadThrottle]
    throttle_scope = 'public_read'

    @extend_schema(tags=['API عمومی'], summary='صفحه عمومی با سکشن‌ها')
    def get(self, request, slug):
        page = Page.objects.filter(slug=slug, status=Page.Status.PUBLISHED).first()
        if not page:
            return Response({'success': False, 'message': 'صفحه یافت نشد یا منتشر نشده است.'},
                            status=404)
        return Response(page_payload(page, request))


class PublicHomeView(APIView):
    """
    تجمیع کامل داده‌های صفحه اصلی سایت — دقیقاً کلیدهای موجود در فرانت‌اند فعلی:
    settings، slides، sections، stats، prizes، jury، faq، menu
    مهاجرت فرانت‌اند از localStorage به API با یک فراخوانی انجام می‌شود.
    """
    permission_classes = [AllowAny]
    throttle_classes = [PublicReadThrottle]
    throttle_scope = 'public_read'

    @extend_schema(tags=['API عمومی'], summary='داده‌های کامل صفحه اصلی')
    def get(self, request):
        from content.services import module_items_for_frontend
        from navigation.services import menu_for_frontend
        from settings_app.services import public_site_settings
        from sliders.services import slides_for_frontend

        page = Page.objects.filter(is_home=True, status=Page.Status.PUBLISHED).first()
        if not page:
            page = Page.objects.filter(status=Page.Status.PUBLISHED).order_by('sort_order').first()

        data = {
            'settings': public_site_settings(request),
            'slides': slides_for_frontend(request),
            'sections': page_payload(page, request)['sections'] if page else [],
            'stats': module_items_for_frontend('statistics'),
            'prizes': module_items_for_frontend('awards'),
            'jury': module_items_for_frontend('jury'),
            'faq': module_items_for_frontend('faq'),
            'menu': menu_for_frontend('main'),
            'page': {'id': page.slug, 'pk': page.pk, 'title': page.title} if page else None,
        }
        return Response(data)
