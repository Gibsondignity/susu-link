import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestAuthentication:
    def test_successful_login(self, api_client, user):
        url = reverse("login")
        data = {"phone_number": user.phone_number, "password": "testpassword123"}
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True
        assert "tokens" in response.data["data"]

    def test_wrong_password(self, api_client, user):
        url = reverse("login")
        data = {"phone_number": user.phone_number, "password": "wrongpassword"}
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert response.data["success"] is False

    def test_unknown_phone(self, api_client):
        url = reverse("login")
        data = {"phone_number": "+233299999999", "password": "somepassword"}
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_disabled_user_cannot_login(self, api_client, user):
        user.is_active = False
        user.save()
        url = reverse("login")
        data = {"phone_number": user.phone_number, "password": "testpassword123"}
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
