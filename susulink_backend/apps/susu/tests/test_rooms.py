import pytest
from django.urls import reverse
from rest_framework import status

from apps.accounts.models import IdentityVerification, User
from apps.susu.models.member import RoomMember
from apps.susu.models.room import SusuRoom


@pytest.fixture
def verified_user(db):
    user = User.objects.create_user(
        phone_number="+233241234501",
        email="ama@example.com",
        first_name="Ama",
        last_name="Mensah",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def unverified_user(db):
    return User.objects.create_user(
        phone_number="+233241234502",
        email="kwame@example.com",
        first_name="Kwame",
        last_name="Asante",
        password="StrongPassword123!",
    )


@pytest.fixture
def second_user(db):
    return User.objects.create_user(
        phone_number="+233251234501",
        email="akosua@example.com",
        first_name="Akosua",
        last_name="Owusu",
        password="StrongPassword123!",
    )


@pytest.fixture
def third_user(db):
    return User.objects.create_user(
        phone_number="+233261234501",
        email="kwabena@example.com",
        first_name="Kwabena",
        last_name="Mensah",
        password="StrongPassword123!",
    )


@pytest.mark.django_db
class TestRoomCreation:
    def test_verified_user_can_create_room(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("room-list")
        data = {
            "name": "Makola Traders",
            "description": "Weekly savings group",
            "contribution_amount": "200.00",
            "frequency": "WEEKLY",
            "contribution_day": "FRIDAY",
            "maximum_members": 7,
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert SusuRoom.objects.filter(name="Makola Traders").exists()

    def test_unverified_user_cannot_create_room(self, api_client, unverified_user):
        api_client.force_authenticate(user=unverified_user)
        url = reverse("room-list")
        data = {
            "name": "Makola Traders",
            "contribution_amount": "200.00",
            "frequency": "WEEKLY",
            "contribution_day": "FRIDAY",
            "maximum_members": 7,
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_owner_membership_created_atomically(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("room-list")
        data = {
            "name": "Makola Traders",
            "contribution_amount": "200.00",
            "frequency": "WEEKLY",
            "contribution_day": "FRIDAY",
            "maximum_members": 7,
        }
        api_client.post(url, data, format="json")
        room = SusuRoom.objects.get(name="Makola Traders")
        assert RoomMember.objects.filter(room=room, user=verified_user, role=RoomMember.Role.OWNER, status=RoomMember.Status.ACTIVE).exists()

    def test_zero_contribution_rejected(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("room-list")
        data = {
            "name": "Makola Traders",
            "contribution_amount": "0.00",
            "frequency": "WEEKLY",
            "contribution_day": "FRIDAY",
            "maximum_members": 7,
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_max_members_below_2_rejected(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("room-list")
        data = {
            "name": "Makola Traders",
            "contribution_amount": "200.00",
            "frequency": "WEEKLY",
            "contribution_day": "FRIDAY",
            "maximum_members": 1,
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_max_members_above_10_rejected(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("room-list")
        data = {
            "name": "Makola Traders",
            "contribution_amount": "200.00",
            "frequency": "WEEKLY",
            "contribution_day": "FRIDAY",
            "maximum_members": 11,
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_weekly_requires_day(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("room-list")
        data = {
            "name": "Makola Traders",
            "contribution_amount": "200.00",
            "frequency": "WEEKLY",
            "maximum_members": 7,
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_daily_rejects_day(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("room-list")
        data = {
            "name": "Daily Savers",
            "contribution_amount": "50.00",
            "frequency": "DAILY",
            "contribution_day": "FRIDAY",
            "maximum_members": 5,
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
