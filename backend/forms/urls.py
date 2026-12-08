"""URLهای عمومی فرم‌ها"""
from django.urls import path

from forms import views

urlpatterns = [
    path('public/forms/register/individual/', views.PublicIndividualRegistrationView.as_view(),
         name='public-register-individual'),
    path('public/forms/register/group/', views.PublicGroupRegistrationView.as_view(),
         name='public-register-group'),
    path('public/forms/register/legal/', views.PublicLegalRegistrationView.as_view(),
         name='public-register-legal'),
    path('public/forms/track/<str:tracking_code>/', views.PublicTrackingView.as_view(),
         name='public-form-track'),
    path('public/forms/upload-file/', views.PublicFormFileUploadView.as_view(),
         name='public-form-upload'),
    path('public/contact/', views.PublicContactView.as_view(), name='public-contact'),
]
