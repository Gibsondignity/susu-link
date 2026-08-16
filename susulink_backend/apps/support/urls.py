from django.urls import path

from apps.support import views

urlpatterns = [
    path("cases/", views.SupportCaseListView.as_view(), name="support-case-list"),
    path("cases/create/", views.create_support_case_view, name="support-case-create"),
    path("cases/<uuid:pk>/", views.SupportCaseDetailView.as_view(), name="support-case-detail"),
    path("cases/<uuid:case_id>/messages/", views.SupportCaseMessageListView.as_view(), name="support-case-message-list"),
    path("cases/<uuid:case_id>/messages/create/", views.create_support_message_view, name="support-case-message-create"),
    path("cases/<uuid:case_id>/assign/", views.assign_support_case_view, name="support-case-assign"),
    path("cases/<uuid:case_id>/status/", views.update_support_case_status_view, name="support-case-status-update"),
]
