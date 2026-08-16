from rest_framework import serializers

from apps.support.choices import SupportCaseCategory, SupportCasePriority, SupportCaseStatus
from apps.support.models import SupportCase, SupportCaseMessage


class SupportCaseSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source="get_category_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    priority_display = serializers.CharField(source="get_priority_display", read_only=True)

    class Meta:
        model = SupportCase
        fields = [
            "id",
            "reference",
            "category",
            "category_display",
            "subject",
            "description",
            "status",
            "status_display",
            "priority",
            "priority_display",
            "room",
            "cycle",
            "round",
            "reported_user",
            "assigned_to",
            "resolution_note",
            "resolved_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "reference",
            "status",
            "priority",
            "assigned_to",
            "resolution_note",
            "resolved_at",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        category = attrs.get("category")
        reported_user = attrs.get("reported_user")
        if category != SupportCaseCategory.REPORT_MEMBER and reported_user is not None:
            raise serializers.ValidationError({"reported_user": "Only set reported_user for REPORT_MEMBER cases."})
        return attrs


class SupportCaseCreateSerializer(serializers.ModelSerializer):
    room_id = serializers.UUIDField(required=False, allow_null=True)
    cycle_id = serializers.UUIDField(required=False, allow_null=True)
    round_id = serializers.UUIDField(required=False, allow_null=True)
    reported_user_id = serializers.UUIDField(required=False, allow_null=True)

    class Meta:
        model = SupportCase
        fields = [
            "category",
            "subject",
            "description",
            "room_id",
            "cycle_id",
            "round_id",
            "reported_user_id",
            "priority",
        ]

    def validate(self, attrs):
        category = attrs.get("category")
        reported_user_id = attrs.get("reported_user_id")
        if category != SupportCaseCategory.REPORT_MEMBER and reported_user_id is not None:
            raise serializers.ValidationError({"reported_user_id": "Only set reported_user_id for REPORT_MEMBER cases."})
        if category == SupportCaseCategory.REPORT_MEMBER and reported_user_id is None:
            raise serializers.ValidationError({"reported_user_id": "reported_user_id is required for REPORT_MEMBER cases."})
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        room_id = validated_data.pop("room_id", None)
        cycle_id = validated_data.pop("cycle_id", None)
        round_id = validated_data.pop("round_id", None)
        reported_user_id = validated_data.pop("reported_user_id", None)

        room = None
        cycle = None
        round_obj = None
        reported_user = None

        if room_id:
            from apps.susu.models.room import SusuRoom
            room = SusuRoom.objects.filter(id=room_id).first()
            if not room:
                raise serializers.ValidationError({"room_id": "Room not found."})

        if cycle_id:
            from apps.susu.models.cycle import SusuCycle
            cycle = SusuCycle.objects.filter(id=cycle_id).first()
            if not cycle:
                raise serializers.ValidationError({"cycle_id": "Cycle not found."})

        if round_id:
            from apps.susu.models.financial import ContributionRound
            round_obj = ContributionRound.objects.filter(id=round_id).first()
            if not round_obj:
                raise serializers.ValidationError({"round_id": "Round not found."})

        if reported_user_id:
            from apps.accounts.models import User
            reported_user = User.objects.filter(id=reported_user_id).first()
            if not reported_user:
                raise serializers.ValidationError({"reported_user_id": "User not found."})

        from apps.support.services import SupportService
        return SupportService.create_case(
            user=user,
            category=validated_data["category"],
            subject=validated_data["subject"],
            description=validated_data["description"],
            room=room,
            cycle=cycle,
            round=round_obj,
            reported_user=reported_user,
            priority=validated_data.get("priority"),
        )


class SupportCaseMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source="sender.full_name", read_only=True)
    is_staff_reply = serializers.BooleanField(read_only=True)

    class Meta:
        model = SupportCaseMessage
        fields = [
            "id",
            "case",
            "sender",
            "sender_name",
            "message",
            "is_staff_reply",
            "created_at",
        ]
        read_only_fields = fields


class SupportCaseMessageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportCaseMessage
        fields = ["message"]

    def validate(self, attrs):
        case = self.context["case"]
        user = self.context["request"].user
        is_staff = user.is_staff or user.is_superuser

        if not is_staff and case.user_id != user.id:
            raise serializers.ValidationError({"message": "You cannot reply to this case."})

        if case.status not in (SupportCaseStatus.OPEN, SupportCaseStatus.IN_REVIEW):
            raise serializers.ValidationError({"message": "Cannot reply to a closed case."})

        return attrs

    def create(self, validated_data):
        case = self.context["case"]
        user = self.context["request"].user
        is_staff = user.is_staff or user.is_superuser

        from apps.support.services import SupportService
        return SupportService.add_message(
            case=case,
            sender=user,
            message=validated_data["message"],
            is_staff_reply=is_staff,
        )
