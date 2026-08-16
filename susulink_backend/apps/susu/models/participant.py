import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


class CycleParticipant(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cycle = models.ForeignKey("susu.SusuCycle", on_delete=models.CASCADE, related_name="participants")
    room_member = models.ForeignKey("susu.RoomMember", on_delete=models.PROTECT, related_name="cycle_participations")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cycle_participations")
    joined_cycle_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "cycle_participants"
        indexes = [
            models.Index(fields=["cycle", "user"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["cycle", "user"],
                name="susu_cycles_unique_user_per_cycle",
            )
        ]

    def __str__(self):
        return f"{self.user_id} - Cycle {self.cycle_id}"
