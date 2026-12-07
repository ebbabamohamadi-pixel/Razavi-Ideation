"""URLهای عمومی CMS"""
from django.urls import path

from cms import web_views

urlpatterns = [
    path('web/home/', web_views.PublicHomeView.as_view(), name='public-home'),
    path('web/pages/<slug:slug>/', web_views.PublicPageView.as_view(), name='public-page'),
]
