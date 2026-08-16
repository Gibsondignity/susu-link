import pytest
from django.urls import reverse
from rest_framework import status

from apps.notifications.choices import NotificationType
from apps.notifications.models import Notification, NotificationPreference
from apps.accounts.models import User


pytestmark = pytest.mark.django_db


class TestNotificationAPI:
    def test_list_own_notifications(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        Notification.objects.create(user=verified_user, notification_type=NotificationType.ROOM_JOIN_REQUEST, title="t", message="m")
        other_user = User.objects.create_user(
            phone_number="+233271234567",
            email="other2@example.com",
            first_name="Other",
            last_name="User",
            password="otherpassword123",
        )
        Notification.objects.create(user=other_user, notification_type=NotificationType.ROOM_JOIN_REQUEST, title="t", message="m")
        url = reverse("notification-list")
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        results = response.json()
        assert len(results) == 1
        assert results[0]["id"] == str(Notification.objects.get(user=verified_user).id)

    def test_cannot_read_another_users_notification(self, api_client, verified_user, second_user):
        api_client.force_authenticate(user=verified_user)
        notification = Notification.objects.create(user=second_user, notification_type=NotificationType.ROOM_JOIN_REQUEST, title="t", message="m")
        url = reverse("notification-mark-read", kwargs={"uuid": notification.id})
        response = api_client.post(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN
        notification.refresh_from_db()
        assert notification.is_read is False

    def test_mark_notification_read(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        notification = Notification.objects.create(user=verified_user, notification_type=NotificationType.ROOM_JOIN_REQUEST, title="t", message="m")
        url = reverse("notification-mark-read", kwargs={"uuid": notification.id})
        response = api_client.post(url)
        assert response.status_code == status.HTTP_200_OK
        notification.refresh_from_db()
        assert notification.is_read is True
        assert notification.read_at is not None

    def test_mark_all_read(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        Notification.objects.create(user=verified_user, notification_type=NotificationType.ROOM_JOIN_REQUEST, title="t", message="m")
        Notification.objects.create(user=verified_user, notification_type=NotificationType.ROOM_JOIN_APPROVED, title="t2", message="m2")
        url = reverse("notification-read-all")
        response = api_client.post(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["data"]["marked_count"] == 2
        assert Notification.objects.filter(user=verified_user, is_read=False).count() == 0

    def test_unread_count(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        Notification.objects.create(user=verified_user, notification_type=NotificationType.ROOM_JOIN_REQUEST, title="t", message="m")
        Notification.objects.create(user=verified_user, notification_type=NotificationType.ROOM_JOIN_APPROVED, title="t2", message="m2", is_read=True)
        url = reverse("notification-unread-count")
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["data"]["unread_count"] == 1

    def test_filter_by_is_read(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        Notification.objects.create(user=verified_user, notification_type=NotificationType.ROOM_JOIN_REQUEST, title="t", message="m")
        n2 = Notification.objects.create(user=verified_user, notification_type=NotificationType.ROOM_JOIN_APPROVED, title="t2", message="m2")
        n2.is_read = True
        n2.save()
        url = reverse("notification-list")
        response = api_client.get(url, {"is_read": "true"})
        assert response.status_code == status.HTTP_200_OK
        results = response.json()
        assert len(results) == 1

    def test_filter_by_notification_type(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        Notification.objects.create(user=verified_user, notification_type=NotificationType.ROOM_JOIN_REQUEST, title="t", message="m")
        Notification.objects.create(user=verified_user, notification_type=NotificationType.VOTING_OPENED, title="t2", message="m2")
        url = reverse("notification-list")
        response = api_client.get(url, {"notification_type": NotificationType.VOTING_OPENED})
        assert response.status_code == status.HTTP_200_OK
        results = response.json()
        assert len(results) == 1

    def test_preference_get(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("notification-preferences")
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()["data"]
        assert data["in_app_enabled"] is True

    def test_preference_update(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("notification-preferences")
        response = api_client.patch(url, {"sms_enabled": True, "voting_notifications": False})
        assert response.status_code == status.HTTP_200_OK
        data = response.json()["data"]
        assert data["sms_enabled"] is True
        assert data["voting_notifications"] is False
