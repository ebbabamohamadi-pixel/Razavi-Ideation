from django.urls import path

from settings_app import views

urlpatterns = [
    path('web/settings/', views.PublicSiteSettingView.as_view(), name='public-settings'),
]
