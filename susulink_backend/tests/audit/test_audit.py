import pytest
from django.urls import reverse

from apps.audit.models import AuditLog


@pytest.mark.django_db
class TestAudit:
    def test_login_creates_audit_event(self, api_client, user):
        url = reverse("login")
        data = {"phone_number": user.phone_number, "password": "testpassword123"}
        api_client.post(url, data, format="json")
        assert AuditLog.objects.filter(action="USER_LOGGED_IN", actor=user).exists()

    def test_password_change_creates_audit_event(self, api_client, user):
        api_client.force_authenticate(user=user)
        url = reverse("change-password")
        data = {
            "current_password": "testpassword123",
            "new_password": "NewStrongPassword123!",
            "new_password_confirm": "NewStrongPassword123!",
        }
        api_client.post(url, data, format="json")
        assert AuditLog.objects.filter(action="PASSWORD_CHANGED", actor=user).exists()
