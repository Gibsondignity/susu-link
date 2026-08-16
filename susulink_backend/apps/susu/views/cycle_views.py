import logging

from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.susu.models.cycle import SusuCycle
from apps.susu.models.member import RoomMember
from apps.susu.models.room import SusuRoom
from apps.susu.selectors.room import get_room_cycles
from apps.susu.serializers.cycle import CycleDetailSerializer, CycleListSerializer
from apps.susu.services.room_service import start_cycle

logger = logging.getLogger(__name__)


class RoomCycleListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CycleListSerializer

    def get_queryset(self):
        room = get_object_or_404(
            SusuRoom,
            memberships__user=self.request.user,
            memberships__status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING],
        )
        return get_room_cycles(room)


class CycleDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CycleDetailSerializer

    def get_queryset(self):
        user = self.request.user
        return SusuCycle.objects.filter(
            room__memberships__user=user,
            room__memberships__status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING],
        ).distinct()


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def start_cycle_view(request, room_id):
    try:
        room = SusuRoom.objects.get(pk=room_id)
    except SusuRoom.DoesNotExist:
        return Response(
            {"success": False, "message": "Room not found.", "errors": {}},
            status=status.HTTP_404_NOT_FOUND,
        )
    if room.owner_id != request.user.id:
        return Response(
            {"success": False, "message": "Only the room owner can start a cycle.", "errors": {}},
            status=status.HTTP_403_FORBIDDEN,
        )
    try:
        cycle = start_cycle(room=room, user=request.user)
    except ValueError as exc:
        return Response(
            {"success": False, "message": str(exc), "errors": {}},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(
        {"success": True, "message": "Cycle started.", "data": CycleDetailSerializer(cycle).data},
        status=status.HTTP_201_CREATED,
    )
