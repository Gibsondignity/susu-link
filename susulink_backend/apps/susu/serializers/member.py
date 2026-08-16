from rest_framework import serializers

from apps.accounts.serializers_profile import UserMeSerializer
from apps.susu.models.member import RoomMember


class JoinRoomSerializer(serializers.Serializer):
    room_code = serializers.CharField(max_length=20)


class RoomMembershipSerializer(serializers.ModelSerializer):
    user = UserMeSerializer(read_only=True)

    class Meta:
        model = RoomMember
        fields = [
            "id",
            "user",
            "role",
            "status",
            "joined_at",
            "approved_at",
            "left_at",
            "removed_at",
            "created_at",
        ]
        read_only_fields = fields


class MembershipApprovalSerializer(serializers.Serializer):
    membership_id = serializers.UUIDField()
