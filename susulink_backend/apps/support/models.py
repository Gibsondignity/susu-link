import uuid

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.support.choices import SupportCaseCategory, SupportCasePriority, SupportCaseStatus
from apps.support.utils import generate_support_reference


class SupportCase(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="support_cases")
    room = models.ForeignKey("susu.SusuRoom", on_delete=models.SET_NULL, null=True, blank=True, related_name="support_cases")
    cycle = models.ForeignKey("susu.SusuCycle", on_delete=models.SET_NULL, null=True, blank=True, related_name="support_cases")
    round = models.ForeignKey("susu.ContributionRound", on_delete=models.SET_NULL, null=True, blank=True, related_name="support_cases")
    category = models.CharField(max_length=30, choices=SupportCaseCategory.CHOICES)
    subject = models.CharField(max_length=255)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=SupportCaseStatus.CHOICES, default=SupportCaseStatus.OPEN)
    priority = models.CharField(max_length=10, choices=SupportCasePriority.CHOICES, default=SupportCasePriority.MEDIUM)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_support_cases",
    )
    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reported_support_cases",
    )
    reference = models.CharField(max_length=20, unique=True, db_index=True)
    resolution_note = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "support_cases"
        indexes = [
            models.Index(fields=["user", "status", "created_at"]),
            models.Index(fields=["reference"]),
            models.Index(fields=["category", "status"]),
        ]

    def __str__(self):
        return f"{self.reference} - {self.user_id} - {self.category}"

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = generate_support_reference()
        super().save(*args, **kwargs)


class SupportCaseMessage(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    case = models.ForeignKey(SupportCase, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="support_messages")
    message = models.TextField()
    is_staff_reply = models.BooleanField(default=False)

    class Meta:
        db_table = "support_case_messages"
        indexes = [
            models.Index(fields=["case", "created_at"]),
        ]

    def __str__(self):
        return f"{self.case_id} - {self.sender_id} - {self.created_at}"
