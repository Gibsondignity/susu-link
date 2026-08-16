from rest_framework import serializers

from apps.susu.models.payout import PayoutIntent


class PayoutIntentSerializer(serializers.ModelSerializer):
    masked_account_number = serializers.SerializerMethodField()

    class Meta:
        model = PayoutIntent
        fields = [
            "id",
            "status",
            "recipient_name_snapshot",
            "account_name_snapshot",
            "masked_account_number",
            "provider_snapshot",
            "amount",
            "currency",
            "block_reason",
            "failure_reason",
            "provider_reference",
            "prepared_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_masked_account_number(self, obj):
        return obj.masked_account_number


class PayoutIntentDetailSerializer(PayoutIntentSerializer):
    recipient = serializers.SerializerMethodField()
    round = serializers.SerializerMethodField()
    cycle = serializers.SerializerMethodField()

    class Meta(PayoutIntentSerializer.Meta):
        fields = PayoutIntentSerializer.Meta.fields + [
            "recipient",
            "round",
            "cycle",
            "idempotency_key",
        ]

    def get_recipient(self, obj):
        return {
            "id": str(obj.recipient.id),
            "name": obj.recipient_name_snapshot,
            "phone_number": obj.recipient.phone_number,
        }

    def get_round(self, obj):
        return {
            "id": str(obj.round.id),
            "round_number": obj.round.round_number,
            "status": obj.round.status,
        }

    def get_cycle(self, obj):
        return {
            "id": str(obj.cycle.id),
            "cycle_number": obj.cycle.cycle_number,
        }
