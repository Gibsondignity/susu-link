from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.views_auth import (
    change_password_view,
    login_view,
    logout_view,
    me_view,
    register_view,
)

urlpatterns = [
    path("register/", register_view, name="register"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("me/", me_view, name="me"),
    path("change-password/", change_password_view, name="change-password"),
]
