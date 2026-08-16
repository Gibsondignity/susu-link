from rest_framework import serializers

from apps.accounts.models import PayoutAccount


class PayoutAccountSerializer(serializers.ModelSerializer):
    masked_account_number = serializers.SerializerMethodField()

    class Meta:
        model = PayoutAccount
        fields = [
            "id",
            "provider",
            "account_number",
            "masked_account_number",
            "account_name",
            "is_verified",
            "is_primary",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "masked_account_number",
            "is_verified",
            "created_at",
            "updated_at",
        ]

    def get_masked_account_number(self, obj):
        number = obj.account_number
        if len(number) <= 6:
            return number
        return f"{number[:3]} XXX {number[-4:]}"


class PayoutAccountCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PayoutAccount
        fields = [
            "provider",
            "account_number",
            "account_name",
        ]

    def validate(self, attrs):
        provider = attrs.get("provider")
        account_number = attrs.get("account_number", "")
        if provider in ("MTN_MOMO", "TELECEL_CASH", "AT_MONEY") and not account_number.startswith(("0", "+")):
            raise serializers.ValidationError({"account_number": "Invalid mobile money number."})
        return attrs
