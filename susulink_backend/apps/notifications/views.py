import logging

from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.notifications.models import Notification, NotificationPreference
from apps.notifications.serializers import (
    NotificationPreferenceSerializer,
    NotificationSerializer,
    UnreadCountSerializer,
)
from apps.notifications.services import NotificationService

logger = logging.getLogger(__name__)


class NotificationListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = NotificationSerializer

    def get_queryset(self):
        filters = {}
        is_read = self.request.query_params.get("is_read")
        if is_read is not None:
            filters["is_read"] = is_read.lower() == "true"
        notification_type = self.request.query_params.get("notification_type")
        if notification_type:
            filters["notification_type"] = notification_type
        return NotificationService.get_notifications(self.request.user, filters=filters)


class UnreadCountView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UnreadCountSerializer

    def get(self, request):
        count = NotificationService.get_unread_count(request.user)
        return Response({"success": True, "data": {"unread_count": count}}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def mark_notification_read_view(request, uuid):
    notification = get_object_or_404(Notification, pk=uuid)
    try:
        NotificationService.mark_read(notification, request.user)
    except ValueError as exc:
        return Response(
            {"success": False, "message": str(exc), "errors": {}},
            status=status.HTTP_403_FORBIDDEN,
        )
    return Response(
        {"success": True, "message": "Notification marked as read.", "data": NotificationSerializer(notification).data},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def mark_all_notifications_read_view(request):
    count = NotificationService.mark_all_read(request.user)
    return Response(
        {"success": True, "message": f"{count} notifications marked as read.", "data": {"marked_count": count}},
        status=status.HTTP_200_OK,
    )


class NotificationPreferenceView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = NotificationPreferenceSerializer

    def get(self, request):
        pref, _ = NotificationPreference.objects.get_or_create(user=request.user)
        serializer = self.get_serializer(pref)
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)

    def put(self, request):
        pref, _ = NotificationPreference.objects.get_or_create(user=request.user)
        serializer = self.get_serializer(pref, data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)

    def patch(self, request):
        pref, _ = NotificationPreference.objects.get_or_create(user=request.user)
        serializer = self.get_serializer(pref, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)
