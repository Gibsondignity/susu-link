import pytest
from django.urls import reverse
from rest_framework import status

from apps.accounts.models import PayoutAccount


@pytest.mark.django_db
class TestPayoutAccounts:
    def test_authenticated_user_can_create_account(self, api_client, user):
        api_client.force_authenticate(user=user)
        url = reverse("payout-list")
        data = {
            "provider": "MTN_MOMO",
            "account_number": "0241234567",
            "account_name": "Kwame Asante",
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert PayoutAccount.objects.filter(user=user).count() == 1

    def test_user_cannot_access_another_users_payout_account(self, api_client, user, other_user):
        api_client.force_authenticate(user=user)
        account = PayoutAccount.objects.create(
            user=other_user,
            provider="MTN_MOMO",
            account_number="0241234567",
            account_name="Other User",
        )
        url = reverse("payout-detail", kwargs={"pk": account.id})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_only_one_primary_account_allowed(self, api_client, user):
        api_client.force_authenticate(user=user)
        PayoutAccount.objects.create(
            user=user,
            provider="MTN_MOMO",
            account_number="0241234567",
            account_name="Kwame Asante",
            is_primary=True,
        )
        url = reverse("payout-list")
        data = {
            "provider": "TELECEL_CASH",
            "account_number": "0251234567",
            "account_name": "Kwame Asante",
            "is_primary": True,
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert PayoutAccount.objects.filter(user=user, is_primary=True).count() == 1
