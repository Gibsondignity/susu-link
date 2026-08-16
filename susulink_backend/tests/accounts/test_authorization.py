import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestAuthorization:
    def test_unauthenticated_profile_access_rejected(self, api_client):
        url = reverse("profile")
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_user_can_retrieve_own_profile(self, api_client, user):
        api_client.force_authenticate(user=user)
        url = reverse("profile")
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["id"] == str(user.id)
