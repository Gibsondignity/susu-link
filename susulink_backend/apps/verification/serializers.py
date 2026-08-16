from rest_framework import serializers


class OTPRequestSerializer(serializers.Serializer):
    phone_number = serializers.CharField(required=True)


class OTPVerifySerializer(serializers.Serializer):
    otp = serializers.CharField(required=True, max_length=6, min_length=6)
