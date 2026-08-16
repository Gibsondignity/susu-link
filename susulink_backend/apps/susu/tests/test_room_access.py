import pytest
from django.urls import reverse
from rest_framework import status

from apps.accounts.models import User
from apps.susu.models.member import RoomMember
from apps.susu.models.room import SusuRoom


@pytest.mark.django_db
class TestRoomAccess:
    def test_member_can_view_room(self, api_client, verified_user):
        room = SusuRoom.objects.create(
            owner=verified_user,
            name="Makola Traders",
            contribution_amount=200,
            frequency=SusuRoom.Frequency.WEEKLY,
            contribution_day="FRIDAY",
            maximum_members=7,
            room_code="MAK-8245",
        )
        RoomMember.objects.create(room=room, user=verified_user, role=RoomMember.Role.OWNER, status=RoomMember.Status.ACTIVE)
        api_client.force_authenticate(user=verified_user)
        url = reverse("room-detail", kwargs={"pk": room.id})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK

    def test_unrelated_user_cannot_view_room(self, api_client, second_user):
        owner = User.objects.create_user(
            phone_number="+233241234701",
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
        )
        api_client.force_authenticate(user=second_user)
        url = reverse("room-detail", kwargs={"pk": room.id})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND
