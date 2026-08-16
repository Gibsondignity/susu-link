import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.accounts.models import User
from apps.core.models import TimeStampedModel


class SusuRoom(TimeStampedModel):
    class Frequency(models.TextChoices):
        DAILY = "DAILY", "Daily"
        WEEKLY = "WEEKLY", "Weekly"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        RECRUITING = "RECRUITING", "Recruiting"
        READY = "READY", "Ready"
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        DISSOLVED = "DISSOLVED", "Dissolved"

    class DayOfWeek(models.TextChoices):
        MONDAY = "MONDAY", "Monday"
        TUESDAY = "TUESDAY", "Tuesday"
        WEDNESDAY = "WEDNESDAY", "Wednesday"
        THURSDAY = "THURSDAY", "Thursday"
        FRIDAY = "FRIDAY", "Friday"
        SATURDAY = "SATURDAY", "Saturday"
        SUNDAY = "SUNDAY", "Sunday"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name="owned_rooms")
    room_code = models.CharField(max_length=20, unique=True, db_index=True)
    contribution_amount = models.DecimalField(max_digits=12, decimal_places=2)
    frequency = models.CharField(max_length=10, choices=Frequency.choices)
    contribution_day = models.CharField(
        max_length=10,
        choices=DayOfWeek.choices,
        blank=True,
        null=True,
    )
    maximum_members = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    dissolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "susu_rooms"
        indexes = [
            models.Index(fields=["owner"]),
            models.Index(fields=["status"]),
            models.Index(fields=["room_code"]),
        ]
        constraints = [
            models.CheckConstraint(
                check=Q(maximum_members__gte=2) & Q(maximum_members__lte=10),
                name="susu_rooms_maximum_members_range",
            ),
            models.CheckConstraint(
                check=Q(contribution_amount__gt=0),
                name="susu_rooms_contribution_amount_positive",
            ),
            models.UniqueConstraint(
                fields=["owner"],
                condition=Q(status__in=["DRAFT", "RECRUITING", "READY", "ACTIVE"]),
                name="susu_rooms_unique_active_owner",
            ),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        if self.frequency == self.Frequency.WEEKLY and not self.contribution_day:
            raise ValidationError({"contribution_day": "Weekly rooms must specify a contribution day."})
        if self.frequency == self.Frequency.DAILY and self.contribution_day:
            raise ValidationError({"contribution_day": "Daily rooms must not specify a contribution day."})
        if self.contribution_amount <= 0:
            raise ValidationError({"contribution_amount": "Contribution amount must be greater than zero."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def active_member_count(self):
        from apps.susu.models.member import RoomMember
        return self.memberships.filter(status=RoomMember.Status.ACTIVE).count()

    @property
    def active_cycle(self):
        from apps.susu.models.cycle import SusuCycle
        return self.cycles.filter(status=SusuCycle.Status.ACTIVE).first()

    def can_start_cycle(self):
        from apps.susu.models.member import RoomMember
        if self.status != self.Status.READY:
            return False, "Room is not in READY status."
        if self.active_cycle:
            return False, "Room already has an active cycle."
        active_members = self.memberships.filter(status=RoomMember.Status.ACTIVE)
        if active_members.count() < 2:
            return False, "At least 2 active members are required."
        return True, ""

    def can_update_terms(self):
        return not self.active_cycle and self.status not in (self.Status.DISSOLVED, self.Status.COMPLETED)
