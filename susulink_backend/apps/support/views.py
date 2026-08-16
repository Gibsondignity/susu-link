import logging

from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.audit.services import record_audit
from apps.support.choices import SupportCaseStatus
from apps.support.models import SupportCase, SupportCaseMessage
from apps.support.serializers import SupportCaseCreateSerializer, SupportCaseMessageCreateSerializer, SupportCaseMessageSerializer, SupportCaseSerializer
from apps.support.services import SupportService

logger = logging.getLogger(__name__)


class SupportCaseListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SupportCaseSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser:
            return SupportCase.objects.all().order_by("-created_at")
        return SupportCase.objects.filter(user=user).order_by("-created_at")


class SupportCaseDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SupportCaseSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser:
            return SupportCase.objects.all()
        return SupportCase.objects.filter(user=user)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def create_support_case_view(request):
    serializer = SupportCaseCreateSerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    case = serializer.save()
    response_serializer = SupportCaseSerializer(case)
    return Response(
        {"success": True, "message": "Support case created.", "data": response_serializer.data},
        status=status.HTTP_201_CREATED,
    )


class SupportCaseMessageListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SupportCaseMessageSerializer

    def get_queryset(self):
        case_id = self.kwargs.get("case_id")
        case = get_object_or_404(SupportCase, pk=case_id)
        user = self.request.user
        if user.is_staff or user.is_superuser or case.user_id == user.id:
            return case.messages.select_related("sender").all()
        return SupportCaseMessage.objects.none()


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def create_support_message_view(request, case_id):
    case = get_object_or_404(SupportCase, pk=case_id)
    user = request.user
    if not (user.is_staff or user.is_superuser or case.user_id == user.id):
        return Response(
            {"success": False, "message": "You cannot reply to this case.", "errors": {}},
            status=status.HTTP_403_FORBIDDEN,
        )
    serializer = SupportCaseMessageCreateSerializer(data=request.data, context={"case": case, "request": request})
    serializer.is_valid(raise_exception=True)
    message = serializer.save()
    response_serializer = SupportCaseMessageSerializer(message)
    return Response(
        {"success": True, "message": "Reply added.", "data": response_serializer.data},
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def assign_support_case_view(request, case_id):
    user = request.user
    if not (user.is_staff or user.is_superuser):
        return Response(
            {"success": False, "message": "Only staff can assign cases.", "errors": {}},
            status=status.HTTP_403_FORBIDDEN,
        )
    case = get_object_or_404(SupportCase, pk=case_id)
    assigned_to_id = request.data.get("assigned_to_id")
    assigned_to = None
    if assigned_to_id:
        from apps.accounts.models import User
        assigned_to = User.objects.filter(id=assigned_to_id).first()
        if not assigned_to:
            return Response(
                {"success": False, "message": "Assigned user not found.", "errors": {}},
                status=status.HTTP_400_BAD_REQUEST,
            )
    case.assigned_to = assigned_to
    case.save()
    record_audit(
        actor=user,
        action="SUPPORT_CASE_ASSIGNED",
        resource_type="SupportCase",
        resource_id=str(case.id),
        metadata={"reference": case.reference, "assigned_to_id": str(assigned_to.id) if assigned_to else None},
    )
    return Response({"success": True, "message": "Case assigned.", "data": SupportCaseSerializer(case).data}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def update_support_case_status_view(request, case_id):
    user = request.user
    if not (user.is_staff or user.is_superuser):
        return Response(
            {"success": False, "message": "Only staff can update case status.", "errors": {}},
            status=status.HTTP_403_FORBIDDEN,
        )
    case = get_object_or_404(SupportCase, pk=case_id)
    new_status = request.data.get("status")
    resolution_note = request.data.get("resolution_note", "")
    if not new_status:
        return Response(
            {"success": False, "message": "status is required.", "errors": {}},
            status=status.HTTP_400_BAD_REQUEST,
        )
    valid_statuses = dict(SupportCaseStatus.CHOICES).keys()
    if new_status not in valid_statuses:
        return Response(
            {"success": False, "message": f"Invalid status. Choose from {valid_statuses}.", "errors": {}},
            status=status.HTTP_400_BAD_REQUEST,
        )
    case = SupportService.update_status(
        case=case,
        new_status=new_status,
        resolution_note=resolution_note,
        actor=user,
    )
    return Response({"success": True, "message": "Case updated.", "data": SupportCaseSerializer(case).data}, status=status.HTTP_200_OK)
