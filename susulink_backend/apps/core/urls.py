from django.urls import path

from apps.core.views import health, ready

urlpatterns = [
    path("", health, name="health"),
    path("ready/", ready, name="ready"),
]
