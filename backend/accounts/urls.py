"""URLهای اپ accounts — احراز هویت"""
from django.urls import path

from accounts import views

urlpatterns = [
    path('login/', views.LoginView.as_view(), name='auth-login'),
    path('refresh/', views.TokenRefreshAPIView.as_view(), name='auth-refresh'),
    path('logout/', views.LogoutView.as_view(), name='auth-logout'),
    path('me/', views.MeView.as_view(), name='auth-me'),
    path('change-password/', views.ChangePasswordView.as_view(), name='auth-change-password'),
    path('reset-password/', views.PasswordResetRequestView.as_view(), name='auth-reset-password'),
    path('reset-password/confirm/', views.PasswordResetConfirmView.as_view(), name='auth-reset-password-confirm'),
]
