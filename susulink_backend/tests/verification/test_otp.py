from unittest.mock import patch

import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestOTP:
    @patch("apps.verification.services.otp._generate_otp", return_value="123456")
    def test_successful_verification(self, mock_otp, api_client, user):
        api_client.force_authenticate(user=user)
        request_url = reverse("phone-request-otp")
        api_client.post(request_url, {"phone_number": user.phone_number}, format="json")

        verify_url = reverse("phone-verify-otp")
        response = api_client.post(verify_url, {"otp": "123456"}, format="json")
        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.phone_verified is True

    @patch("apps.verification.services.otp._generate_otp", return_value="123456")
    def test_used_otp_cannot_be_reused(self, mock_otp, api_client, user):
        api_client.force_authenticate(user=user)
        request_url = reverse("phone-request-otp")
        api_client.post(request_url, {"phone_number": user.phone_number}, format="json")

        verify_url = reverse("phone-verify-otp")
        api_client.post(verify_url, {"otp": "123456"}, format="json")

        response = api_client.post(verify_url, {"otp": "123456"}, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
