import pytest
from rest_framework.test import APIClient
from apps.accounts.models import IdentityVerification, User
from apps.susu.models.member import RoomMember
from apps.susu.models.room import SusuRoom


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def verified_user(db):
    user = User.objects.create_user(
        phone_number="+233241234501",
        email="ama@example.com",
        first_name="Ama",
        last_name="Mensah",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def second_user(db):
    user = User.objects.create_user(
        phone_number="+233241234601",
        email="akosua@example.com",
        first_name="Akosua",
        last_name="Owusu",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def third_user(db):
    user = User.objects.create_user(
        phone_number="+233241234701",
        email="kwame@example.com",
        first_name="Kwame",
        last_name="Asante",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def fourth_user(db):
    user = User.objects.create_user(
        phone_number="+233241234801",
        email="kwabena@example.com",
        first_name="Kwabena",
        last_name="Mensah",
        password="StrongPassword123!",
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user


@pytest.fixture
def room_with_members(verified_user, second_user, third_user, fourth_user):
    room = SusuRoom.objects.create(
        owner=verified_user,
        name="Test Room",
        contribution_amount=200,
        frequency=SusuRoom.Frequency.WEEKLY,
        contribution_day="FRIDAY",
        maximum_members=4,
        room_code="TST-1234",
        status=SusuRoom.Status.ACTIVE,
    )
    members = []
    for user in [verified_user, second_user, third_user, fourth_user]:
        members.append(RoomMember.objects.create(
            room=room,
            user=user,
            role=RoomMember.Role.OWNER if user == verified_user else RoomMember.Role.MEMBER,
            status=RoomMember.Status.ACTIVE,
        ))
    return room, members


@pytest.fixture
def staff_user(db):
    user = User.objects.create_user(
        phone_number="+233241234000",
        email="staff@example.com",
        first_name="Staff",
        last_name="User",
        password="StaffPassword123!",
        is_staff=True,
    )
    IdentityVerification.objects.create(user=user, status="VERIFIED")
    return user
