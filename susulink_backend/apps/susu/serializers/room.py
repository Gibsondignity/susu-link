from rest_framework import serializers

from apps.susu.models.room import SusuRoom


class RoomCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SusuRoom
        fields = [
            "name",
            "description",
            "contribution_amount",
            "frequency",
            "contribution_day",
            "maximum_members",
        ]

    def validate_maximum_members(self, value):
        if value < 2 or value > 10:
            raise serializers.ValidationError("Maximum members must be between 2 and 10.")
        return value

    def validate_contribution_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Contribution amount must be greater than zero.")
        return value

    def validate(self, attrs):
        frequency = attrs.get("frequency")
        contribution_day = attrs.get("contribution_day")
        if frequency == SusuRoom.Frequency.WEEKLY and not contribution_day:
            raise serializers.ValidationError(
                {"contribution_day": "Weekly rooms must specify a contribution day."}
            )
        if frequency == SusuRoom.Frequency.DAILY and contribution_day:
            raise serializers.ValidationError(
                {"contribution_day": "Daily rooms must not specify a contribution day."}
            )
        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        validated_data["owner"] = user
        validated_data["room_code"] = __import__("apps.susu.utils", fromlist=["generate_unique_room_code"]).generate_unique_room_code()
        return super().create(validated_data)


class RoomListSerializer(serializers.ModelSerializer):
    owner_name = serializers.SerializerMethodField()
    active_member_count = serializers.SerializerMethodField()
    current_cycle = serializers.SerializerMethodField()

    class Meta:
        model = SusuRoom
        fields = [
            "id",
            "name",
            "room_code",
            "contribution_amount",
            "frequency",
            "contribution_day",
            "maximum_members",
            "active_member_count",
            "status",
            "owner_name",
            "current_cycle",
            "created_at",
        ]

    def get_owner_name(self, obj):
        return obj.owner.full_name or obj.owner.phone_number

    def get_active_member_count(self, obj):
        return obj.active_member_count

    def get_current_cycle(self, obj):
        cycle = obj.active_cycle
        if not cycle:
            return None
        return {
            "id": str(cycle.id),
            "cycle_number": cycle.cycle_number,
            "status": cycle.status,
        }


class RoomDetailSerializer(serializers.ModelSerializer):
    owner_name = serializers.SerializerMethodField()
    active_member_count = serializers.SerializerMethodField()
    current_cycle = serializers.SerializerMethodField()

    class Meta:
        model = SusuRoom
        fields = [
            "id",
            "name",
            "description",
            "room_code",
            "contribution_amount",
            "frequency",
            "contribution_day",
            "maximum_members",
            "active_member_count",
            "status",
            "owner_name",
            "current_cycle",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_owner_name(self, obj):
        return obj.owner.full_name or obj.owner.phone_number

    def get_active_member_count(self, obj):
        return obj.active_member_count

    def get_current_cycle(self, obj):
        cycle = obj.active_cycle
        if not cycle:
            return None
        return {
            "id": str(cycle.id),
            "cycle_number": cycle.cycle_number,
            "status": cycle.status,
        }


class RoomUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SusuRoom
        fields = [
            "name",
            "description",
            "contribution_amount",
            "frequency",
            "contribution_day",
            "maximum_members",
        ]

    def validate_maximum_members(self, value):
        if value < 2 or value > 10:
            raise serializers.ValidationError("Maximum members must be between 2 and 10.")
        return value

    def validate(self, attrs):
        instance = self.instance
        if instance and not instance.can_update_terms():
            raise serializers.ValidationError(
                "Cannot update room terms while a cycle is active or room is completed/dissolved."
            )
        frequency = attrs.get("frequency", instance.frequency if instance else None)
        contribution_day = attrs.get("contribution_day", instance.contribution_day if instance else None)
        if frequency == SusuRoom.Frequency.WEEKLY and not contribution_day:
            raise serializers.ValidationError(
                {"contribution_day": "Weekly rooms must specify a contribution day."}
            )
        if frequency == SusuRoom.Frequency.DAILY and contribution_day:
            raise serializers.ValidationError(
                {"contribution_day": "Daily rooms must not specify a contribution day."}
            )
        return attrs


class RoomPreviewSerializer(serializers.Serializer):
    name = serializers.CharField()
    owner_name = serializers.CharField()
    contribution_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    frequency = serializers.CharField()
    members = serializers.IntegerField()
    maximum_members = serializers.IntegerField()
    status = serializers.CharField()
