from django.db import models
from django.utils import timezone

from apps.accounts.models import User
from apps.core.models import TimeStampedModel


class PhoneVerification(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="phone_verifications")
    phone_number = models.CharField(max_length=20)
    otp_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    attempt_count = models.PositiveIntegerField(default=0)
    is_used = models.BooleanField(default=False)

    class Meta:
        db_table = "phone_verifications"
        indexes = [
            models.Index(fields=["user", "is_used", "created_at"]),
        ]

    def __str__(self):
        return f"OTP for {self.phone_number}"

    def is_expired(self):
        return timezone.now() > self.expires_at
