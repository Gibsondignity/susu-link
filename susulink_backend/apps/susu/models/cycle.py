import uuid

from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.core.models import TimeStampedModel


class SusuCycle(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey("susu.SusuRoom", on_delete=models.PROTECT, related_name="cycles")
    cycle_number = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    contribution_amount_snapshot = models.DecimalField(max_digits=12, decimal_places=2)
    frequency_snapshot = models.CharField(max_length=10)
    contribution_day_snapshot = models.CharField(
        max_length=10,
        blank=True,
        null=True,
    )
    member_count_snapshot = models.PositiveIntegerField()
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "susu_cycles"
        indexes = [
            models.Index(fields=["room", "cycle_number"]),
            models.Index(fields=["room", "status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["room", "cycle_number"],
                name="susu_cycles_unique_room_cycle_number",
            ),
            models.UniqueConstraint(
                fields=["room"],
                condition=Q(status="ACTIVE"),
                name="susu_cycles_unique_active_cycle_per_room",
            ),
        ]

    def __str__(self):
        return f"{self.room_id} - Cycle {self.cycle_number} ({self.status})"

    def start(self):
        if self.status != self.Status.PENDING:
            raise ValueError("Only pending cycles can be started.")
        self.status = self.Status.ACTIVE
        self.started_at = timezone.now()
        self.save()
