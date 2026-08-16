from rest_framework import serializers

from apps.accounts.models import User, UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            "user",
            "date_of_birth",
            "region",
            "digital_address",
            "profile_photo",
            "preferred_language",
        ]
        read_only_fields = ["user"]


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            "date_of_birth",
            "region",
            "digital_address",
            "profile_photo",
            "preferred_language",
        ]


class UserMeSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "phone_number",
            "email",
            "first_name",
            "last_name",
            "phone_verified",
            "email_verified",
            "created_at",
            "updated_at",
            "profile",
        ]
        read_only_fields = fields
