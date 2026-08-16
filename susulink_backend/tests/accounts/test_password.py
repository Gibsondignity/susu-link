import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestPassword:
    def test_correct_password_change(self, api_client, user):
        api_client.force_authenticate(user=user)
        url = reverse("change-password")
        data = {
            "current_password": "testpassword123",
            "new_password": "NewStrongPassword123!",
            "new_password_confirm": "NewStrongPassword123!",
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.check_password("NewStrongPassword123!")

    def test_incorrect_current_password(self, api_client, user):
        api_client.force_authenticate(user=user)
        url = reverse("change-password")
        data = {
            "current_password": "wrongpassword",
            "new_password": "NewStrongPassword123!",
            "new_password_confirm": "NewStrongPassword123!",
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
