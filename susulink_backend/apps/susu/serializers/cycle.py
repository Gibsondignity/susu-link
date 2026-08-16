from rest_framework import serializers

from apps.susu.models.cycle import SusuCycle
from apps.susu.models.participant import CycleParticipant
from apps.susu.serializers.member import RoomMembershipSerializer


class CycleListSerializer(serializers.ModelSerializer):
    participant_count = serializers.SerializerMethodField()

    class Meta:
        model = SusuCycle
        fields = [
            "id",
            "cycle_number",
            "status",
            "contribution_amount_snapshot",
            "frequency_snapshot",
            "contribution_day_snapshot",
            "member_count_snapshot",
            "participant_count",
            "started_at",
            "completed_at",
            "created_at",
        ]
        read_only_fields = fields

    def get_participant_count(self, obj):
        return obj.participants.count()


class CycleDetailSerializer(serializers.ModelSerializer):
    participants = serializers.SerializerMethodField()

    class Meta:
        model = SusuCycle
        fields = [
            "id",
            "room",
            "cycle_number",
            "status",
            "contribution_amount_snapshot",
            "frequency_snapshot",
            "contribution_day_snapshot",
            "member_count_snapshot",
            "participants",
            "started_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_participants(self, obj):
        qs = CycleParticipant.objects.filter(cycle=obj).select_related("user")
        return RoomMembershipSerializer([p.room_member for p in qs], many=True).data
