from django.urls import path

from apps.verification.views import request_otp_view, verify_otp_view
from apps.verification.views_status import VerificationStatusView

urlpatterns = [
    path("phone/request-otp/", request_otp_view, name="phone-request-otp"),
    path("phone/verify-otp/", verify_otp_view, name="phone-verify-otp"),
    path("status/", VerificationStatusView.as_view(), name="verification-status"),
]
