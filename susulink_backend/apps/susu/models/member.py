import uuid

from django.db import models
from django.utils import timezone

from apps.accounts.models import User
from apps.core.models import TimeStampedModel


class RoomMember(TimeStampedModel):
    class Role(models.TextChoices):
        OWNER = "OWNER", "Owner"
        MEMBER = "MEMBER", "Member"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACTIVE = "ACTIVE", "Active"
        REJECTED = "REJECTED", "Rejected"
        LEFT = "LEFT", "Left"
        REMOVED = "REMOVED", "Removed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey("susu.SusuRoom", on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="room_memberships")
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.MEMBER)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    joined_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_memberships",
    )
    left_at = models.DateTimeField(null=True, blank=True)
    removed_at = models.DateTimeField(null=True, blank=True)
    removed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="removed_memberships",
    )
    removal_reason = models.TextField(blank=True)

    class Meta:
        db_table = "room_members"
        indexes = [
            models.Index(fields=["room", "status"]),
            models.Index(fields=["user", "status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["room", "user"],
                name="susu_rooms_unique_user_room_membership",
            )
        ]

    def __str__(self):
        return f"{self.user.phone_number} - {self.room_id} ({self.status})"

    def approve(self, approved_by_user):
        if self.status != self.Status.PENDING:
            raise ValueError("Only pending memberships can be approved.")
        if str(self.room.owner_id) != str(approved_by_user.id):
            raise ValueError("Only the room owner can approve memberships.")
        self.status = self.Status.ACTIVE
        self.approved_at = timezone.now()
        self.approved_by = approved_by_user
        self.joined_at = self.approved_at
        self.save()

    def reject(self, rejected_by_user):
        if self.status != self.Status.PENDING:
            raise ValueError("Only pending memberships can be rejected.")
        if str(self.room.owner_id) != str(rejected_by_user.id):
            raise ValueError("Only the room owner can reject memberships.")
        self.status = self.Status.REJECTED
        self.approved_at = timezone.now()
        self.approved_by = rejected_by_user
        self.save()

    def remove(self, removed_by_user, reason=""):
        if self.status != self.Status.ACTIVE:
            raise ValueError("Only active members can be removed.")
        if str(self.room.owner_id) != str(removed_by_user.id):
            raise ValueError("Only the room owner can remove members.")
        if self.role == self.Role.OWNER:
            raise ValueError("Owner cannot be removed through this endpoint.")
        from apps.susu.models.cycle import SusuCycle
        if SusuCycle.objects.filter(room=self.room, status=SusuCycle.Status.ACTIVE).exists():
            raise ValueError("Cannot remove members while a cycle is active.")
        self.status = self.Status.REMOVED
        self.removed_at = timezone.now()
        self.removed_by = removed_by_user
        self.removal_reason = reason
        self.save()

    def leave(self):
        if self.status != self.Status.ACTIVE:
            raise ValueError("Only active members can leave.")
        if self.role == self.Role.OWNER:
            raise ValueError("Owner cannot leave normally. Dissolve the room instead.")
        from apps.susu.models.cycle import SusuCycle
        if SusuCycle.objects.filter(room=self.room, status=SusuCycle.Status.ACTIVE).exists():
            raise ValueError("Cannot leave while a cycle is active.")
        self.status = self.Status.LEFT
        self.left_at = timezone.now()
        self.save()
