import logging

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.audit.services import record_audit
from apps.susu.models.member import RoomMember
from apps.susu.models.room import SusuRoom
from apps.susu.permissions import IsRoomOwner, IsRoomOwnerOrReadOnly, IsVerifiedUser
from apps.susu.selectors.room import (
    get_room_join_requests,
    get_room_members,
    get_user_rooms,
)
from apps.susu.serializers.member import JoinRoomSerializer, RoomMembershipSerializer
from apps.susu.serializers.room import (
    RoomCreateSerializer,
    RoomDetailSerializer,
    RoomListSerializer,
    RoomPreviewSerializer,
    RoomUpdateSerializer,
)
from apps.susu.services.room_service import (
    approve_member,
    create_room,
    dissolve_room,
    leave_room,
    reject_member,
    remove_member,
    request_join,
)

logger = logging.getLogger(__name__)


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def get_room_members_view(request, room_id):
    room = get_object_or_404(SusuRoom, pk=room_id)
    if not room.memberships.filter(user=request.user, status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING]).exists():
        return Response(
            {"success": False, "message": "You are not a member of this room.", "errors": {}},
            status=status.HTTP_403_FORBIDDEN,
        )
    members = get_room_members(room)
    serializer = RoomMembershipSerializer(members, many=True)
    return Response(
        {"success": True, "message": "Members retrieved successfully.", "data": serializer.data},
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def get_room_join_requests_view(request, room_id):
    room = get_object_or_404(SusuRoom, pk=room_id)
    if room.owner_id != request.user.id:
        return Response(
            {"success": False, "message": "Only the room owner can view join requests.", "errors": {}},
            status=status.HTTP_403_FORBIDDEN,
        )
    requests = get_room_join_requests(room)
    serializer = RoomMembershipSerializer(requests, many=True)
    return Response(
        {"success": True, "message": "Join requests retrieved successfully.", "data": serializer.data},
        status=status.HTTP_200_OK,
    )


class RoomListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated, IsVerifiedUser]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return RoomCreateSerializer
        return RoomListSerializer

    def get_queryset(self):
        return get_user_rooms(self.request.user)

    @transaction.atomic
    def perform_create(self, serializer):
        room = create_room(
            owner=self.request.user,
            name=serializer.validated_data["name"],
            description=serializer.validated_data.get("description", ""),
            contribution_amount=serializer.validated_data["contribution_amount"],
            frequency=serializer.validated_data["frequency"],
            contribution_day=serializer.validated_data.get("contribution_day"),
            maximum_members=serializer.validated_data["maximum_members"],
        )
        return room


class RoomDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated, IsRoomOwnerOrReadOnly]
    serializer_class = RoomDetailSerializer

    def get_queryset(self):
        user = self.request.user
        return SusuRoom.objects.filter(
            memberships__user=user,
            memberships__status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING],
        ).distinct()

    def get_serializer_class(self):
        if self.request.method in ["PUT", "PATCH"]:
            return RoomUpdateSerializer
        return RoomDetailSerializer

    def perform_update(self, serializer):
        room = serializer.save()
        record_audit(
            actor=self.request.user,
            action="SUSU_ROOM_UPDATED",
            resource_type="SusuRoom",
            resource_id=str(room.id),
            ip_address=getattr(self.request, "_audit_ip_address", None),
            user_agent=getattr(self.request, "_audit_user_agent", ""),
        )
        return room


class RoomPreviewView(generics.GenericAPIView):
    serializer_class = RoomPreviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, room_code):
        room = get_object_or_404(SusuRoom, room_code__iexact=room_code)
        data = {
            "name": room.name,
            "owner_name": room.owner.full_name or room.owner.phone_number,
            "contribution_amount": room.contribution_amount,
            "frequency": room.frequency,
            "members": room.active_member_count,
            "maximum_members": room.maximum_members,
            "status": room.status,
        }
        return Response(data, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated, IsVerifiedUser])
def join_room_view(request):
    serializer = JoinRoomSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    room_code = serializer.validated_data["room_code"]
    try:
        member = request_join(user=request.user, room_code=room_code)
    except ValueError as exc:
        return Response(
            {"success": False, "message": str(exc), "errors": {}},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(
        {"success": True, "message": "Join request submitted.", "data": RoomMembershipSerializer(member).data},
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated, IsRoomOwner])
def approve_member_view(request, room_id, membership_id):
    try:
        room = SusuRoom.objects.get(pk=room_id)
    except SusuRoom.DoesNotExist:
        return Response(
            {"success": False, "message": "Room not found.", "errors": {}},
            status=status.HTTP_404_NOT_FOUND,
        )
    try:
        member = approve_member(room=room, membership_id=membership_id, approved_by=request.user)
    except ValueError as exc:
        return Response(
            {"success": False, "message": str(exc), "errors": {}},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(
        {"success": True, "message": "Member approved.", "data": RoomMembershipSerializer(member).data},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated, IsRoomOwner])
def reject_member_view(request, room_id, membership_id):
    try:
        room = SusuRoom.objects.get(pk=room_id)
    except SusuRoom.DoesNotExist:
        return Response(
            {"success": False, "message": "Room not found.", "errors": {}},
            status=status.HTTP_404_NOT_FOUND,
        )
    try:
        member = reject_member(room=room, membership_id=membership_id, rejected_by=request.user)
    except ValueError as exc:
        return Response(
            {"success": False, "message": str(exc), "errors": {}},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(
        {"success": True, "message": "Member rejected.", "data": RoomMembershipSerializer(member).data},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated, IsRoomOwner])
def remove_member_view(request, room_id, membership_id):
    try:
        room = SusuRoom.objects.get(pk=room_id)
    except SusuRoom.DoesNotExist:
        return Response(
            {"success": False, "message": "Room not found.", "errors": {}},
            status=status.HTTP_404_NOT_FOUND,
        )
    reason = request.data.get("reason", "")
    try:
        member = remove_member(room=room, membership_id=membership_id, removed_by=request.user, reason=reason)
    except ValueError as exc:
        return Response(
            {"success": False, "message": str(exc), "errors": {}},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(
        {"success": True, "message": "Member removed.", "data": RoomMembershipSerializer(member).data},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def leave_room_view(request, room_id):
    try:
        room = SusuRoom.objects.get(pk=room_id)
    except SusuRoom.DoesNotExist:
        return Response(
            {"success": False, "message": "Room not found.", "errors": {}},
            status=status.HTTP_404_NOT_FOUND,
        )
    try:
        member = leave_room(room=room, user=request.user)
    except ValueError as exc:
        return Response(
            {"success": False, "message": str(exc), "errors": {}},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(
        {"success": True, "message": "Left room successfully.", "data": RoomMembershipSerializer(member).data},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated, IsRoomOwner])
def dissolve_room_view(request, room_id):
    try:
        room = SusuRoom.objects.get(pk=room_id)
    except SusuRoom.DoesNotExist:
        return Response(
            {"success": False, "message": "Room not found.", "errors": {}},
            status=status.HTTP_404_NOT_FOUND,
        )
    try:
        room = dissolve_room(room=room, user=request.user)
    except ValueError as exc:
        return Response(
            {"success": False, "message": str(exc), "errors": {}},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(
        {"success": True, "message": "Room dissolved.", "data": {"room_id": str(room.id)}},
        status=status.HTTP_200_OK,
    )
