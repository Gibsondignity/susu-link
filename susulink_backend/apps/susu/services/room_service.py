import logging

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit
from apps.notifications.choices import NotificationType
from apps.notifications.services import NotificationService
from apps.susu.models.cycle import SusuCycle
from apps.susu.models.member import RoomMember
from apps.susu.models.participant import CycleParticipant
from apps.susu.models.room import SusuRoom
from apps.susu.utils import generate_unique_room_code

User = get_user_model()
logger = logging.getLogger(__name__)


def create_room(owner, name, description, contribution_amount, frequency, contribution_day, maximum_members):
    with transaction.atomic():
        room = SusuRoom.objects.create(
            owner=owner,
            name=name,
            description=description,
            contribution_amount=contribution_amount,
            frequency=frequency,
            contribution_day=contribution_day,
            maximum_members=maximum_members,
            room_code=generate_unique_room_code(),
            status=SusuRoom.Status.RECRUITING,
        )
        RoomMember.objects.create(
            room=room,
            user=owner,
            role=RoomMember.Role.OWNER,
            status=RoomMember.Status.ACTIVE,
            joined_at=timezone.now(),
            approved_at=timezone.now(),
            approved_by=owner,
        )
        record_audit(
            actor=owner,
            action="SUSU_ROOM_CREATED",
            resource_type="SusuRoom",
            resource_id=str(room.id),
            metadata={"room_code": room.room_code, "maximum_members": maximum_members},
        )
        return room


def request_join(user, room_code):
    try:
        room = SusuRoom.objects.get(room_code__iexact=room_code)
    except SusuRoom.DoesNotExist:
        raise ValueError("Room not found.")

    if room.status not in (SusuRoom.Status.RECRUITING, SusuRoom.Status.READY):
        raise ValueError("Room is not accepting new members.")

    if RoomMember.objects.filter(room=room, user=user).exists():
        raise ValueError("You have already requested to join this room.")

    active_count = room.memberships.filter(status=RoomMember.Status.ACTIVE).count()
    if active_count >= room.maximum_members:
        raise ValueError("Room has reached maximum capacity.")

    member = RoomMember.objects.create(
        room=room,
        user=user,
        role=RoomMember.Role.MEMBER,
        status=RoomMember.Status.PENDING,
    )
    record_audit(
        actor=user,
        action="ROOM_JOIN_REQUESTED",
        resource_type="RoomMember",
        resource_id=str(member.id),
        metadata={"room_id": str(room.id), "room_code": room.room_code},
    )
    NotificationService.create(
        user=room.owner,
        notification_type=NotificationType.ROOM_JOIN_REQUEST,
        title="New join request",
        message=f"{user.full_name or user.phone_number} requested to join {room.name}.",
        data={"room_id": str(room.id)},
        event_key=f"ROOM_JOIN_REQUEST:{room.id}:{user.id}",
        actor=user,
    )
    return member


def approve_member(room, membership_id, approved_by):
    try:
        membership = RoomMember.objects.get(id=membership_id, room=room)
    except RoomMember.DoesNotExist:
        raise ValueError("Membership not found.")

    if membership.status != RoomMember.Status.PENDING:
        raise ValueError("Only pending memberships can be approved.")

    if room.owner_id != approved_by.id:
        raise ValueError("Only the room owner can approve memberships.")

    with transaction.atomic():
        active_count = room.memberships.filter(status=RoomMember.Status.ACTIVE).count()
        if active_count >= room.maximum_members:
            raise ValueError("Room has reached maximum capacity.")

        membership.approve(approved_by)
        record_audit(
            actor=approved_by,
            action="ROOM_MEMBER_APPROVED",
            resource_type="RoomMember",
            resource_id=str(membership.id),
            metadata={"room_id": str(room.id), "user_id": str(membership.user_id)},
        )
        NotificationService.create(
            user=membership.user,
            notification_type=NotificationType.ROOM_JOIN_APPROVED,
            title="Join request approved",
            message=f"Your request to join {room.name} has been approved.",
            data={"room_id": str(room.id)},
            event_key=f"ROOM_JOIN_APPROVED:{membership.id}",
            actor=approved_by,
        )
        return membership


def reject_member(room, membership_id, rejected_by):
    try:
        membership = RoomMember.objects.get(id=membership_id, room=room)
    except RoomMember.DoesNotExist:
        raise ValueError("Membership not found.")

    if membership.status != RoomMember.Status.PENDING:
        raise ValueError("Only pending memberships can be rejected.")

    if room.owner_id != rejected_by.id:
        raise ValueError("Only the room owner can reject memberships.")

    membership.reject(rejected_by)
    record_audit(
        actor=rejected_by,
        action="ROOM_MEMBER_REJECTED",
        resource_type="RoomMember",
        resource_id=str(membership.id),
        metadata={"room_id": str(room.id), "user_id": str(membership.user_id)},
    )
    NotificationService.create(
        user=membership.user,
        notification_type=NotificationType.ROOM_JOIN_REJECTED,
        title="Join request rejected",
        message=f"Your request to join {room.name} has been rejected.",
        data={"room_id": str(room.id)},
        event_key=f"ROOM_JOIN_REJECTED:{membership.id}",
        actor=rejected_by,
    )
    return membership


def remove_member(room, membership_id, removed_by, reason=""):
    try:
        membership = RoomMember.objects.get(id=membership_id, room=room)
    except RoomMember.DoesNotExist:
        raise ValueError("Membership not found.")

    membership.remove(removed_by, reason=reason)
    record_audit(
        actor=removed_by,
        action="ROOM_MEMBER_REMOVED",
        resource_type="RoomMember",
        resource_id=str(membership.id),
        metadata={"room_id": str(room.id), "user_id": str(membership.user_id), "reason": reason},
    )
    return membership


def leave_room(room, user):
    try:
        membership = RoomMember.objects.get(room=room, user=user)
    except RoomMember.DoesNotExist:
        raise ValueError("Membership not found.")

    membership.leave()
    record_audit(
        actor=user,
        action="ROOM_MEMBER_LEFT",
        resource_type="RoomMember",
        resource_id=str(membership.id),
        metadata={"room_id": str(room.id)},
    )
    return membership


def dissolve_room(room, user):
    if room.owner_id != user.id:
        raise ValueError("Only the room owner can dissolve the room.")

    if room.active_cycle:
        raise ValueError("Cannot dissolve a room with an active cycle.")

    if room.status == SusuRoom.Status.DISSOLVED:
        raise ValueError("Room is already dissolved.")

    room.status = SusuRoom.Status.DISSOLVED
    room.dissolved_at = timezone.now()
    room.save()
    record_audit(
        actor=user,
        action="SUSU_ROOM_DISSOLVED",
        resource_type="SusuRoom",
        resource_id=str(room.id),
        metadata={"room_code": room.room_code},
    )
    return room


def start_cycle(room, user):
    if room.owner_id != user.id:
        raise ValueError("Only the room owner can start a cycle.")

    can_start, message = room.can_start_cycle()
    if not can_start:
        raise ValueError(message)

    with transaction.atomic():
        room_for_update = SusuRoom.objects.select_for_update().get(pk=room.pk)
        active_members = list(RoomMember.objects.filter(room=room_for_update, status=RoomMember.Status.ACTIVE).select_for_update())
        if len(active_members) < 2:
            raise ValueError("At least 2 active members are required.")

        last_cycle = SusuCycle.objects.filter(room=room_for_update).order_by("-cycle_number").first()
        next_cycle_number = (last_cycle.cycle_number + 1) if last_cycle else 1

        cycle = SusuCycle.objects.create(
            room=room_for_update,
            cycle_number=next_cycle_number,
            status=SusuCycle.Status.PENDING,
            contribution_amount_snapshot=room_for_update.contribution_amount,
            frequency_snapshot=room_for_update.frequency,
            contribution_day_snapshot=room_for_update.contribution_day,
            member_count_snapshot=len(active_members),
        )
        cycle.start()

        for member in active_members:
            CycleParticipant.objects.create(
                cycle=cycle,
                room_member=member,
                user=member.user,
            )

        room_for_update.status = SusuRoom.Status.ACTIVE
        room_for_update.save()

        record_audit(
            actor=user,
            action="SUSU_CYCLE_STARTED",
            resource_type="SusuCycle",
            resource_id=str(cycle.id),
            metadata={"room_id": str(room_for_update.id), "cycle_number": next_cycle_number},
        )
        NotificationService.create(
            user=user,
            notification_type=NotificationType.NEXT_ROUND_OPENED,
            title=f"Cycle {next_cycle_number} started",
            message=f"Cycle {next_cycle_number} of {room_for_update.name} has been started.",
            data={"room_id": str(room_for_update.id), "cycle_id": str(cycle.id)},
            event_key=f"CYCLE_STARTED:{cycle.id}",
            actor=user,
        )
        return cycle
