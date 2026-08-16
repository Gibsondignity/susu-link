import pytest

from apps.accounts.models import User


@pytest.fixture
def api_client():
    from rest_framework.test import APIClient
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        phone_number="+233241234567",
        email="test@example.com",
        first_name="Test",
        last_name="User",
        password="testpassword123",
    )


@pytest.fixture
def other_user(db):
    return User.objects.create_user(
        phone_number="+233261234567",
        email="other@example.com",
        first_name="Other",
        last_name="User",
        password="otherpassword123",
    )
