from django.urls import path

from apps.accounts import views_profile

urlpatterns = [
    path("", views_profile.ProfileView.as_view(), name="profile"),
]
