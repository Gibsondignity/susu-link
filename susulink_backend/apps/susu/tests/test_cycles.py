import pytest
from django.urls import reverse
from rest_framework import status

from apps.susu.models.cycle import SusuCycle
from apps.susu.models.member import RoomMember
from apps.susu.models.room import SusuRoom


@pytest.mark.django_db
class TestCycles:
    def test_owner_can_start_cycle(self, api_client, verified_user, second_user):
        room = SusuRoom.objects.create(
            owner=verified_user,
            name="Makola Traders",
            contribution_amount=200,
            frequency=SusuRoom.Frequency.WEEKLY,
            contribution_day="FRIDAY",
            maximum_members=5,
            room_code="MAK-8245",
            status=SusuRoom.Status.READY,
        )
        RoomMember.objects.create(room=room, user=verified_user, role=RoomMember.Role.OWNER, status=RoomMember.Status.ACTIVE)
        RoomMember.objects.create(room=room, user=second_user, role=RoomMember.Role.MEMBER, status=RoomMember.Status.ACTIVE)
        api_client.force_authenticate(user=verified_user)
        url = reverse("cycle-start", kwargs={"room_id": room.id})
        response = api_client.post(url, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert SusuCycle.objects.filter(room=room, status=SusuCycle.Status.ACTIVE).exists()

    def test_member_cannot_start_cycle(self, api_client, second_user, verified_user):
        room = SusuRoom.objects.create(
            owner=verified_user,
            name="Makola Traders",
            contribution_amount=200,
            frequency=SusuRoom.Frequency.WEEKLY,
            contribution_day="FRIDAY",
            maximum_members=5,
            room_code="MAK-8245",
            status=SusuRoom.Status.READY,
        )
        RoomMember.objects.create(room=room, user=verified_user, role=RoomMember.Role.OWNER, status=RoomMember.Status.ACTIVE)
        RoomMember.objects.create(room=room, user=second_user, role=RoomMember.Role.MEMBER, status=RoomMember.Status.ACTIVE)
        api_client.force_authenticate(user=second_user)
        url = reverse("cycle-start", kwargs={"room_id": room.id})
        response = api_client.post(url, format="json")
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_second_active_cycle_rejected(self, api_client, verified_user):
        room = SusuRoom.objects.create(
            owner=verified_user,
            name="Makola Traders",
            contribution_amount=200,
            frequency=SusuRoom.Frequency.WEEKLY,
            contribution_day="FRIDAY",
            maximum_members=5,
            room_code="MAK-8245",
            status=SusuRoom.Status.ACTIVE,
        )
        RoomMember.objects.create(room=room, user=verified_user, role=RoomMember.Role.OWNER, status=RoomMember.Status.ACTIVE)
        SusuCycle.objects.create(
            room=room,
            cycle_number=1,
            status=SusuCycle.Status.ACTIVE,
            contribution_amount_snapshot=200,
            frequency_snapshot=SusuRoom.Frequency.WEEKLY,
            member_count_snapshot=1,
        )
        api_client.force_authenticate(user=verified_user)
        url = reverse("cycle-start", kwargs={"room_id": room.id})
        response = api_client.post(url, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
