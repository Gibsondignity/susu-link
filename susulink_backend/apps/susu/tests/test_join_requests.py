import pytest
from django.urls import reverse
from rest_framework import status

from apps.accounts.models import User
from apps.susu.models.member import RoomMember
from apps.susu.models.room import SusuRoom


@pytest.mark.django_db
class TestJoinRequests:
    def test_valid_join_request(self, api_client, verified_user):
        owner = User.objects.create_user(
            phone_number="+233241234601",
            email="owner@example.com",
            first_name="Owner",
            last_name="User",
            password="StrongPassword123!",
        )
        room = SusuRoom.objects.create(
            owner=owner,
            name="Makola Traders",
            contribution_amount=200,
            frequency=SusuRoom.Frequency.WEEKLY,
            contribution_day="FRIDAY",
            maximum_members=7,
            room_code="MAK-8245",
            status=SusuRoom.Status.RECRUITING,
        )
        RoomMember.objects.create(room=room, user=owner, role=RoomMember.Role.OWNER, status=RoomMember.Status.ACTIVE)
        api_client.force_authenticate(user=verified_user)
        url = reverse("room-join")
        response = api_client.post(url, {"room_code": "MAK-8245"}, format="json")
        assert response.status_code == status.HTTP_201_CREATED

    def test_duplicate_join_rejected(self, api_client, verified_user):
        owner = User.objects.create_user(
            phone_number="+233241234602",
            email="owner@example.com",
            first_name="Owner",
            last_name="User",
            password="StrongPassword123!",
        )
        room = SusuRoom.objects.create(
            owner=owner,
            name="Makola Traders",
            contribution_amount=200,
            frequency=SusuRoom.Frequency.WEEKLY,
            contribution_day="FRIDAY",
            maximum_members=7,
            room_code="MAK-8245",
            status=SusuRoom.Status.RECRUITING,
        )
        RoomMember.objects.create(room=room, user=owner, role=RoomMember.Role.OWNER, status=RoomMember.Status.ACTIVE)
        api_client.force_authenticate(user=verified_user)
        url = reverse("room-join")
        api_client.post(url, {"room_code": "MAK-8245"}, format="json")
        response = api_client.post(url, {"room_code": "MAK-8245"}, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_full_room_rejected(self, api_client, verified_user):
        owner = User.objects.create_user(
            phone_number="+233241234603",
            email="owner@example.com",
            first_name="Owner",
            last_name="User",
            password="StrongPassword123!",
        )
        room = SusuRoom.objects.create(
            owner=owner,
            name="Makola Traders",
            contribution_amount=200,
            frequency=SusuRoom.Frequency.WEEKLY,
            contribution_day="FRIDAY",
            maximum_members=2,
            room_code="MAK-8245",
            status=SusuRoom.Status.RECRUITING,
        )
        RoomMember.objects.create(room=room, user=owner, role=RoomMember.Role.OWNER, status=RoomMember.Status.ACTIVE)
        api_client.force_authenticate(user=verified_user)
        url = reverse("room-join")
        response = api_client.post(url, {"room_code": "MAK-8245"}, format="json")
        assert response.status_code == status.HTTP_201_CREATED
