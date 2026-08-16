import logging

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.audit.services import record_audit
from apps.verification.serializers import OTPRequestSerializer, OTPVerifySerializer
from apps.verification.services.otp import request_otp, verify_otp
from apps.verification.throttles import OTPRequestThrottle, OTPVerifyThrottle

logger = logging.getLogger(__name__)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def request_otp_view(request):
    throttle = OTPRequestThrottle()
    throttle.allow_request(request, None)

    serializer = OTPRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    phone_number = serializer.validated_data["phone_number"]

    verification, _ = request_otp(user=request.user, phone_number=phone_number)

    record_audit(
        actor=request.user,
        action="PHONE_VERIFICATION_REQUESTED",
        resource_type="PhoneVerification",
        resource_id=str(verification.id),
        ip_address=getattr(request, "_audit_ip_address", None),
        user_agent=getattr(request, "_audit_user_agent", ""),
        metadata={"phone_number": phone_number},
    )

    return Response(
        {"success": True, "message": "OTP sent successfully.", "data": {}},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def verify_otp_view(request):
    throttle = OTPVerifyThrottle()
    throttle.allow_request(request, None)

    serializer = OTPVerifySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    otp = serializer.validated_data["otp"]

    success, message = verify_otp(
        user=request.user,
        phone_number=request.user.phone_number,
        otp_code=otp,
    )

    if success:
        record_audit(
            actor=request.user,
            action="PHONE_VERIFIED",
            resource_type="User",
            resource_id=str(request.user.id),
            ip_address=getattr(request, "_audit_ip_address", None),
            user_agent=getattr(request, "_audit_user_agent", ""),
        )
        return Response(
            {"success": True, "message": message, "data": {}},
            status=status.HTTP_200_OK,
        )

    record_audit(
        actor=request.user,
        action="PHONE_VERIFICATION_FAILED",
        resource_type="User",
        resource_id=str(request.user.id),
        ip_address=getattr(request, "_audit_ip_address", None),
        user_agent=getattr(request, "_audit_user_agent", ""),
    )

    return Response(
        {"success": False, "message": message, "errors": {}},
        status=status.HTTP_400_BAD_REQUEST,
    )
