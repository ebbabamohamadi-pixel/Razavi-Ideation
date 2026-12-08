"""داشبورد پنل مدیریت — آمار تجمیعی همه ماژول‌ها (مطابق داشبورد فرانت‌اند)"""
from django.db.models import Count, Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.services import log_activity
from core import roles
from core.permissions import IsStaffRole, role_required


class AdminDashboardView(APIView):
    """آمار کلی داشبورد: تعداد سکشن‌ها، اسلایدها، جوایز، داوران، FAQ، آمار، درخواست‌ها و آخرین فعالیت‌ها"""
    permission_classes = [IsAuthenticated, IsStaffRole]

    @extend_schema(summary='داشبورد مدیریت', tags=['داشبورد'])
    def get(self, request):
        # import داخل تابع برای جلوگیری از import cycle در زمان لود
        from audit.models import ActivityLog
        from content.models import Award, FAQItem, JuryMember, Statistic
        from cms.models import Page, Section
        from forms.models import FormSubmission
        from sliders.models import Slide

        def counts(model, active_field='is_active'):
            qs = model.objects.all()
            return {
                'total': qs.count(),
                'active': qs.filter(**{active_field: True}).count(),
            }

        section_stats = Section.objects.aggregate(
            total=Count('id'), active=Count('id', filter=Q(is_active=True)),
        )
        slide_stats = Slide.objects.aggregate(
            total=Count('id'), active=Count('id', filter=Q(is_active=True)),
        )

        submissions_by_status = dict(
            FormSubmission.objects.values_list('status').annotate(c=Count('id')).order_by()
        )

        recent_activity = [
            {
                'id': log.id,
                'time': log.created_at,
                'user': log.user_display,
                'action': log.get_action_display(),
                'details': log.object_repr,
            }
            for log in ActivityLog.objects.select_related('user')[:10]
        ]

        data = {
            'sections': {'total': section_stats['total'], 'active': section_stats['active']},
            'slides': {'total': slide_stats['total'], 'active': slide_stats['active']},
            'awards': counts(Award),
            'jury': counts(JuryMember),
            'faq': counts(FAQItem),
            'statistics': counts(Statistic),
            'pages': Page.objects.count(),
            'submissions': {
                'total': FormSubmission.objects.count(),
                'by_status': submissions_by_status,
                'new': submissions_by_status.get('new', 0),
            },
            'recent_activity': recent_activity,
        }
        return Response(data, status=status.HTTP_200_OK)


class ExportSiteDataView(APIView):
    """
    خروجی JSON کامل داده‌های سایت برای پشتیبان‌گیری — مطابق کلیدهای پنل فرانت‌اند:
    settings، slides، sections (با آیتم‌ها)، stats، prizes، jury، faq، menu
    همه رکوردها (شامل غیرفعال‌ها) در خروجی می‌آیند تا پشتیبان کامل باشد.
    """
    permission_classes = [IsAuthenticated, role_required(roles.ADMIN, roles.CONTENT_MANAGER)]

    @extend_schema(summary='خروجی کامل داده‌های سایت (پشتیبان JSON)', tags=['داشبورد'])
    def get(self, request):
        from cms.models import Page, Section
        from cms.serializers import SectionSerializer
        from content.models import Award, FAQItem, JuryMember, Statistic
        from content.serializers import (AwardSerializer, FAQItemSerializer,
                                         JuryMemberSerializer, StatisticSerializer)
        from navigation.models import Menu, MenuItem
        from navigation.serializers import MenuItemSerializer
        from settings_app.models import SiteSetting
        from settings_app.serializers import SiteSettingSerializer
        from sliders.models import SliderGroup, Slide
        from sliders.serializers import SlideSerializer

        ctx = {'request': request}
        pages = Page.objects.prefetch_related('sections__items').order_by('sort_order')
        data = {
            'settings': SiteSettingSerializer(SiteSetting.get_solo(), context=ctx).data,
            'slides': SlideSerializer(
                Slide.objects.select_related('group').all(), many=True, context=ctx).data,
            'slider_groups': [
                {'id': g.pk, 'name': g.name, 'code': g.code, 'is_active': g.is_active}
                for g in SliderGroup.objects.all()],
            'pages': [
                {'id': p.pk, 'title': p.title, 'slug': p.slug, 'is_home': p.is_home,
                 'status': p.status}
                for p in pages],
            'sections': SectionSerializer(
                Section.objects.select_related('page').prefetch_related('items').all(),
                many=True, context=ctx).data,
            'stats': StatisticSerializer(Statistic.objects.all(), many=True, context=ctx).data,
            'prizes': AwardSerializer(Award.objects.all(), many=True, context=ctx).data,
            'jury': JuryMemberSerializer(JuryMember.objects.all(), many=True, context=ctx).data,
            'faq': FAQItemSerializer(FAQItem.objects.all(), many=True, context=ctx).data,
            'menus': [
                {'id': m.pk, 'name': m.name, 'code': m.code, 'is_active': m.is_active,
                 'items': MenuItemSerializer(
                     m.items.select_related('menu', 'page', 'parent').all(),
                     many=True, context=ctx).data}
                for m in Menu.objects.all()],
            'exported_at': timezone.now(),
        }
        log_activity(request, 'export', model_name='SiteData', object_repr='خروجی کامل داده‌های سایت')
        return Response(data, status=status.HTTP_200_OK)
