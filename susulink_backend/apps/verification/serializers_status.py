from rest_framework import serializers


class VerificationStatusSerializer(serializers.Serializer):
    phone_verified = serializers.BooleanField()
    email_verified = serializers.BooleanField()
    identity_status = serializers.CharField(source="identity_verifications.first.status", read_only=True)

    def to_representation(self, instance):
        user = instance
        identity = user.identity_verifications.first()
        return {
            "phone_verified": user.phone_verified,
            "email_verified": user.email_verified,
            "identity_status": identity.status if identity else "NOT_STARTED",
        }
