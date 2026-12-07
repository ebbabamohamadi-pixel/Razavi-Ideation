"""روتر مرکزی API مدیریت — همه ViewSetها اینجا ثبت می‌شوند"""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from accounts.views import RolesView, UserViewSet
from audit.views import ActivityLogViewSet
from cms.views import PageViewSet, SectionItemViewSet, SectionViewSet
from content.viewsets import (AnnouncementViewSet, AwardViewSet,
                              ContactInfoViewSet, EventViewSet, FAQItemViewSet,
                              GalleryImageViewSet, GuideFileViewSet,
                              JuryMemberViewSet, NewsArticleViewSet,
                              StatisticViewSet)
from content.public_views import (PublicAnnouncementViewSet, PublicAwardViewSet,
                                  PublicContactInfoViewSet, PublicEventViewSet,
                                  PublicFAQViewSet, PublicGalleryViewSet,
                                  PublicGuideViewSet, PublicJuryViewSet,
                                  PublicNewsViewSet, PublicStatisticViewSet)
from forms.views import (ContactMessageViewSet, FormDefinitionViewSet,
                         FormSubmissionViewSet)
from media_library.views import MediaCategoryViewSet, MediaFileViewSet
from navigation.views import MenuViewSet, MenuItemViewSet
from settings_app.views import SiteSettingView
from sliders.views import SliderGroupViewSet, SlideViewSet

router = DefaultRouter()

# ---------- کاربران ----------
router.register('users', UserViewSet, basename='user')

# ---------- CMS ----------
router.register('cms/pages', PageViewSet, basename='page')
router.register('cms/sections', SectionViewSet, basename='section')
router.register('cms/items', SectionItemViewSet, basename='section-item')
# آیتم‌های نستد یک سکشن: /api/v1/cms/sections/{section_pk}/items/
router.register('cms/sections/(?P<section_pk>[^/.]+)/items', SectionItemViewSet,
                basename='section-item-nested')

# ---------- اسلایدشو ----------
router.register('sliders/groups', SliderGroupViewSet, basename='slider-group')
router.register('sliders/slides', SlideViewSet, basename='slide')

# ---------- منوها ----------
router.register('navigation/menus', MenuViewSet, basename='menu')
router.register('navigation/items', MenuItemViewSet, basename='menu-item')

# ---------- کتابخانه رسانه ----------
router.register('media/categories', MediaCategoryViewSet, basename='media-category')
router.register('media/files', MediaFileViewSet, basename='media-file')

# ---------- محتوا (مدیریت) ----------
router.register('content/news', NewsArticleViewSet, basename='news')
router.register('content/announcements', AnnouncementViewSet, basename='announcement')
router.register('content/events', EventViewSet, basename='event')
router.register('content/awards', AwardViewSet, basename='award')
router.register('content/jury', JuryMemberViewSet, basename='jury-member')
router.register('content/faq', FAQItemViewSet, basename='faq-item')
router.register('content/gallery', GalleryImageViewSet, basename='gallery-image')
router.register('content/guides', GuideFileViewSet, basename='guide-file')
router.register('content/contact-infos', ContactInfoViewSet, basename='contact-info')
router.register('content/statistics', StatisticViewSet, basename='statistic')

# ---------- محتوا (عمومی — فقط منتشرشده‌ها) ----------
router.register('web/news', PublicNewsViewSet, basename='public-news')
router.register('web/announcements', PublicAnnouncementViewSet, basename='public-announcement')
router.register('web/events', PublicEventViewSet, basename='public-event')
router.register('web/awards', PublicAwardViewSet, basename='public-award')
router.register('web/jury', PublicJuryViewSet, basename='public-jury')
router.register('web/faq', PublicFAQViewSet, basename='public-faq')
router.register('web/gallery', PublicGalleryViewSet, basename='public-gallery')
router.register('web/guides', PublicGuideViewSet, basename='public-guide')
router.register('web/contact-infos', PublicContactInfoViewSet, basename='public-contact-info')
router.register('web/statistics', PublicStatisticViewSet, basename='public-statistic')

# ---------- فرم‌ها ----------
router.register('forms/definitions', FormDefinitionViewSet, basename='form-definition')
router.register('forms/submissions', FormSubmissionViewSet, basename='form-submission')
router.register('forms/contact-messages', ContactMessageViewSet, basename='contact-message')

# ---------- تاریخچه تغییرات ----------
router.register('audit/logs', ActivityLogViewSet, basename='activity-log')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/', include('accounts.urls')),
    path('settings/site/', SiteSettingView.as_view(), name='site-setting'),
    path('roles/', RolesView.as_view(), name='roles'),
]
