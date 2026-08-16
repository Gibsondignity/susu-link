from abc import ABC, abstractmethod


class BaseNotificationProvider(ABC):
    channel = ""

    @abstractmethod
    def send(self, notification, recipient):
        pass


class InAppNotificationProvider(BaseNotificationProvider):
    channel = "in_app"

    def send(self, notification, recipient):
        return {"status": "sent", "channel": self.channel, "notification_id": str(notification.id)}


class MockPushNotificationProvider(BaseNotificationProvider):
    channel = "push"

    def send(self, notification, recipient):
        return {"status": "skipped", "channel": self.channel, "reason": "Push provider not configured"}


class MockSMSNotificationProvider(BaseNotificationProvider):
    channel = "sms"

    def send(self, notification, recipient):
        return {"status": "skipped", "channel": self.channel, "reason": "SMS provider not configured"}


class MockEmailNotificationProvider(BaseNotificationProvider):
    channel = "email"

    def send(self, notification, recipient):
        return {"status": "skipped", "channel": self.channel, "reason": "Email provider not configured"}
