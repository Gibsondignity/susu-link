from apps.susu.models.cycle import SusuCycle
from apps.susu.models.member import RoomMember
from apps.susu.models.room import SusuRoom


def get_user_rooms(user):
    return SusuRoom.objects.filter(
        memberships__user=user,
        memberships__status__in=[RoomMember.Status.ACTIVE, RoomMember.Status.PENDING],
    ).distinct()


def get_room_members(room):
    return RoomMember.objects.filter(room=room).select_related("user")


def get_room_join_requests(room):
    return RoomMember.objects.filter(room=room, status=RoomMember.Status.PENDING).select_related("user")


def get_room_cycles(room):
    return SusuCycle.objects.filter(room=room).order_by("-cycle_number")
