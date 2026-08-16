from django.urls import path

from apps.accounts import views_payout

urlpatterns = [
    path("", views_payout.PayoutAccountListCreateView.as_view(), name="payout-list"),
    path("<uuid:pk>/", views_payout.PayoutAccountDetailView.as_view(), name="payout-detail"),
]
