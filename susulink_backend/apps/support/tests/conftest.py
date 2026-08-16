import pytest
from rest_framework.test import APIClient
from apps.accounts.models import IdentityVerification, User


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
