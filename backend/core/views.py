"""داشبورد پنل مدیریت — آمار تجمیعی همه ماژول‌ها (مطابق داشبورد فرانت‌اند)"""
from django.db.models import Count, Q
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core import roles
from core.permissions import IsStaffRole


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
