import pytest
from django.urls import reverse
from rest_framework import status

from apps.accounts.models import User


@pytest.mark.django_db
class TestRegistration:
    def test_valid_registration(self, api_client):
        url = reverse("register")
        data = {
            "first_name": "Kwame",
            "last_name": "Asante",
            "phone_number": "+233241234567",
            "email": "kwame@example.com",
            "password": "StrongPassword123!",
            "password_confirm": "StrongPassword123!",
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert User.objects.filter(phone_number="+233241234567").exists()

    def test_duplicate_phone_rejected(self, api_client, user):
        url = reverse("register")
        data = {
            "first_name": "Ama",
            "last_name": "Mensah",
            "phone_number": user.phone_number,
            "email": "ama@example.com",
            "password": "StrongPassword123!",
            "password_confirm": "StrongPassword123!",
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_weak_password_rejected(self, api_client):
        url = reverse("register")
        data = {
            "first_name": "Ama",
            "last_name": "Mensah",
            "phone_number": "+233241234568",
            "email": "ama@example.com",
            "password": "weak",
            "password_confirm": "weak",
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_phone_normalization(self, api_client):
        url = reverse("register")
        data = {
            "first_name": "Ama",
            "last_name": "Mensah",
            "phone_number": "0241234567",
            "email": "ama2@example.com",
            "password": "StrongPassword123!",
            "password_confirm": "StrongPassword123!",
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert User.objects.filter(phone_number="+233241234567").exists()
