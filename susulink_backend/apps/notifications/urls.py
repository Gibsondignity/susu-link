from django.urls import path

from apps.notifications import views

urlpatterns = [
    path("notifications/", views.NotificationListView.as_view(), name="notification-list"),
    path("notifications/unread-count/", views.UnreadCountView.as_view(), name="notification-unread-count"),
    path("notifications/<uuid:uuid>/read/", views.mark_notification_read_view, name="notification-mark-read"),
    path("notifications/read-all/", views.mark_all_notifications_read_view, name="notification-read-all"),
    path("notification-preferences/", views.NotificationPreferenceView.as_view(), name="notification-preferences"),
]
