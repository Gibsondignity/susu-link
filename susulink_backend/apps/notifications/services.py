import logging

from django.utils import timezone

from apps.audit.services import record_audit
from apps.notifications.choices import NotificationType
from apps.notifications.models import Notification, NotificationDelivery, NotificationPreference
from apps.notifications.providers.base import (
    InAppNotificationProvider,
    MockEmailNotificationProvider,
    MockPushNotificationProvider,
    MockSMSNotificationProvider,
)

logger = logging.getLogger(__name__)

_in_app = InAppNotificationProvider()
_push = MockPushNotificationProvider()
_sms = MockSMSNotificationProvider()
_email = MockEmailNotificationProvider()


class NotificationService:
    @staticmethod
    def _build_event_key(notification_type, **kwargs):
        parts = [notification_type]
        for key in sorted(kwargs):
            parts.append(f"{key}={kwargs[key]}")
        return ":".join(parts)

    @staticmethod
    def _get_preference(user):
        pref, _ = NotificationPreference.objects.get_or_create(user=user)
        return pref

    @staticmethod
    def _get_channel_preference(pref, notification_type):
        if notification_type in (
            NotificationType.CONTRIBUTION_DUE,
            NotificationType.CONTRIBUTION_REMINDER,
        ):
            return pref.contribution_reminders
        if notification_type in (
            NotificationType.VOTING_OPENED,
            NotificationType.VOTING_REMINDER,
            NotificationType.VOTING_RESULT,
        ):
            return pref.voting_notifications
        if notification_type in (
            NotificationType.PAYOUT_PROCESSING,
            NotificationType.PAYOUT_SUCCESSFUL,
            NotificationType.PAYOUT_FAILED,
        ):
            return pref.payout_notifications
        if notification_type in (
            NotificationType.ROOM_JOIN_REQUEST,
            NotificationType.ROOM_JOIN_APPROVED,
            NotificationType.ROOM_JOIN_REJECTED,
            NotificationType.NEXT_ROUND_OPENED,
            NotificationType.CYCLE_COMPLETED,
            NotificationType.ROUND_CONTRIBUTIONS_COMPLETE,
        ):
            return pref.room_notifications
        return True

    @staticmethod
    def create(user, notification_type, title, message, data=None, event_key=None, actor=None):
        if not NotificationService._get_channel_preference(NotificationService._get_preference(user), notification_type):
            return None

        if event_key and Notification.objects.filter(event_key=event_key).exists():
            return None

        data = data or {}
        safe_data = {k: v for k, v in data.items() if k in ("room_id", "cycle_id", "round_id")}
        safe_data["notification_type"] = notification_type

        notification = Notification.objects.create(
            user=user,
            notification_type=notification_type,
            title=title,
            message=message,
            data=safe_data,
            event_key=event_key,
        )

        record_audit(
            actor=actor,
            action="NOTIFICATION_CREATED",
            resource_type="Notification",
            resource_id=str(notification.id),
            metadata={"notification_type": notification_type, "user_id": str(user.id)},
        )

        pref = NotificationService._get_preference(user)
        channels = []
        if pref.in_app_enabled:
            channels.append(_in_app)
        if pref.push_enabled:
            channels.append(_push)
        if pref.sms_enabled:
            channels.append(_sms)
        if pref.email_enabled:
            channels.append(_email)

        for provider in channels:
            try:
                result = provider.send(notification, user)
                status = result.get("status", "failed")
                NotificationDelivery.objects.create(
                    notification=notification,
                    channel=provider.channel,
                    status=NotificationDelivery.Status.SENT if status == "sent" else NotificationDelivery.Status.SKIPPED,
                    attempted_at=timezone.now(),
                    delivered_at=timezone.now() if status == "sent" else None,
                    failure_reason=result.get("reason", ""),
                    provider_reference=result.get("notification_id", ""),
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("Notification delivery failed: %s", exc)
                NotificationDelivery.objects.create(
                    notification=notification,
                    channel=provider.channel,
                    status=NotificationDelivery.Status.FAILED,
                    attempted_at=timezone.now(),
                    failure_reason=str(exc),
                )
                record_audit(
                    actor=None,
                    action="NOTIFICATION_DELIVERY_FAILED",
                    resource_type="NotificationDelivery",
                    resource_id="",
                    metadata={"notification_id": str(notification.id), "channel": provider.channel, "error": str(exc)},
                )

        return notification

    @staticmethod
    def notify_user(user, notification_type, title, message, data=None, event_key=None, actor=None):
        return NotificationService.create(user, notification_type, title, message, data, event_key, actor)

    @staticmethod
    def notify_members(users, notification_type, title_template, message_template, data_provider, event_key_prefix="", actor=None):
        notifications = []
        for user in users:
            data = data_provider(user)
            event_key = f"{event_key_prefix}:{user.id}" if event_key_prefix else None
            notification = NotificationService.create(
                user=user,
                notification_type=notification_type,
                title=title_template.format(**data),
                message=message_template.format(**data),
                data=data,
                event_key=event_key,
                actor=actor,
            )
            if notification:
                notifications.append(notification)
        return notifications

    @staticmethod
    def mark_read(notification, user):
        if notification.user_id != user.id:
            raise ValueError("Cannot mark another user's notification as read.")
        if notification.is_read:
            return notification
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=["is_read", "read_at", "updated_at"])
        record_audit(
            actor=user,
            action="NOTIFICATION_READ",
            resource_type="Notification",
            resource_id=str(notification.id),
            metadata={"user_id": str(user.id)},
        )
        return notification

    @staticmethod
    def mark_all_read(user):
        updated = Notification.objects.filter(user=user, is_read=False).update(
            is_read=True, read_at=timezone.now()
        )
        if updated:
            record_audit(
                actor=user,
                action="NOTIFICATION_READ_ALL",
                resource_type="Notification",
                resource_id="",
                metadata={"user_id": str(user.id), "count": updated},
            )
        return updated

    @staticmethod
    def get_unread_count(user):
        return Notification.objects.filter(user=user, is_read=False).count()

    @staticmethod
    def get_notifications(user, filters=None):
        qs = Notification.objects.filter(user=user)
        if filters:
            if filters.get("is_read") is not None:
                qs = qs.filter(is_read=filters["is_read"])
            if filters.get("notification_type"):
                qs = qs.filter(notification_type=filters["notification_type"])
        return qs.order_by("-created_at")
