import logging

from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.serializers import UserRegistrationSerializer
from apps.accounts.serializers_auth import (
    ChangePasswordSerializer,
    UserDetailSerializer,
    UserLoginSerializer,
)
from apps.accounts.services.authentication import authenticate_user
from apps.accounts.services.registration import register_user
from apps.accounts.throttles import LoginRateThrottle, RegisterRateThrottle
from apps.audit.services import record_audit

logger = logging.getLogger(__name__)


@api_view(["POST"])
@permission_classes([AllowAny])
@transaction.atomic()
def register_view(request):
    throttle = RegisterRateThrottle()
    throttle.allow_request(request, None)

    serializer = UserRegistrationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    validated = serializer.validated_data.copy()
    validated.pop("password_confirm", None)
    user = register_user(**validated)

    record_audit(
        actor=user,
        action="USER_REGISTERED",
        resource_type="User",
        resource_id=str(user.id),
        ip_address=getattr(request, "_audit_ip_address", None),
        user_agent=getattr(request, "_audit_user_agent", ""),
    )

    return Response(
        {
            "success": True,
            "message": "Registration successful.",
            "data": {"user": UserDetailSerializer(user).data},
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    throttle = LoginRateThrottle()
    throttle.allow_request(request, None)

    serializer = UserLoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    phone_number = serializer.validated_data["phone_number"]
    password = serializer.validated_data["password"]

    user = authenticate_user(phone_number=phone_number, password=password)
    if user is None:
        return Response(
            {"success": False, "message": "Invalid credentials.", "errors": {}},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    refresh = RefreshToken.for_user(user)
    record_audit(
        actor=user,
        action="USER_LOGGED_IN",
        resource_type="User",
        resource_id=str(user.id),
        ip_address=getattr(request, "_audit_ip_address", None),
        user_agent=getattr(request, "_audit_user_agent", ""),
    )

    return Response(
        {
            "success": True,
            "message": "Login successful.",
            "data": {
                "user": UserDetailSerializer(user).data,
                "tokens": {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                },
            },
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
def logout_view(request):
    try:
        refresh_token = request.data.get("refresh")
        if refresh_token:
            token = RefreshToken(refresh_token)
            token.blacklist()
    except TokenError:
        return Response(
            {"success": False, "message": "Invalid or expired refresh token.", "errors": {}},
            status=status.HTTP_400_BAD_REQUEST,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Logout token blacklist failed: %s", exc)

    if request.user and request.user.is_authenticated:
        record_audit(
            actor=request.user,
            action="USER_LOGGED_OUT",
            resource_type="User",
            resource_id=str(request.user.id),
            ip_address=getattr(request, "_audit_ip_address", None),
            user_agent=getattr(request, "_audit_user_agent", ""),
        )

    return Response(
        {"success": True, "message": "Logout successful.", "data": {}},
        status=status.HTTP_204_NO_CONTENT,
    )


@api_view(["GET"])
def me_view(request):
    serializer = UserDetailSerializer(request.user)
    return Response(
        {"success": True, "message": "Profile retrieved successfully.", "data": serializer.data},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
def change_password_view(request):
    serializer = ChangePasswordSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = request.user

    if not user.check_password(serializer.validated_data["current_password"]):
        return Response(
            {"success": False, "message": "Current password is incorrect.", "errors": {}},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user.set_password(serializer.validated_data["new_password"])
    user.save(update_fields=["password"])

    record_audit(
        actor=user,
        action="PASSWORD_CHANGED",
        resource_type="User",
        resource_id=str(user.id),
        ip_address=getattr(request, "_audit_ip_address", None),
        user_agent=getattr(request, "_audit_user_agent", ""),
    )

    return Response(
        {"success": True, "message": "Password changed successfully.", "data": {}},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
def token_refresh_view(request):
    from rest_framework_simplejwt.views import TokenRefreshView as DRFTokenRefreshView

    return DRFTokenRefreshView.as_view()(request._request)
