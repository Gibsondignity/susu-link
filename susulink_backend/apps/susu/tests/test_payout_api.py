import pytest
from django.urls import reverse
from rest_framework import status

from apps.accounts.models import User
from apps.susu.services.payout_preparation import PayoutPreparationService


@pytest.mark.django_db
class TestPayoutAuthorization:
    def test_unrelated_user_cannot_view_payout_details(self, api_client, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status="SELECTED").first()
        PayoutPreparationService.prepare(selection.id)

        unrelated_user = User.objects.create_user(
            phone_number="+233240000000",
            email="unrelated@example.com",
            first_name="Unrelated",
            last_name="User",
            password="StrongPassword123!",
        )
        api_client.force_authenticate(user=unrelated_user)
        url = reverse("round-payout-status", kwargs={"round_id": round_obj.id})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_room_owner_cannot_see_full_payout_details(self, api_client, finalized_round_with_winner, verified_user):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status="SELECTED").first()
        PayoutPreparationService.prepare(selection.id)

        api_client.force_authenticate(user=verified_user)
        url = reverse("round-payout-status", kwargs={"round_id": round_obj.id})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        data = response.data["data"]
        assert data is not None
        assert data["status"] == "READY"
        assert "recipient" not in data
        assert "account_number_snapshot" not in data

    def test_selected_user_can_see_own_payout_status(self, api_client, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status="SELECTED").first()
        recipient = selection.user
        PayoutPreparationService.prepare(selection.id)

        api_client.force_authenticate(user=recipient)
        url = reverse("round-payout-status", kwargs={"round_id": round_obj.id})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        data = response.data["data"]
        assert data["status"] == "READY"
        assert data["recipient"]["id"] == str(recipient.id)
        assert "masked_account_number" in data

    def test_my_payout_status_endpoint(self, api_client, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status="SELECTED").first()
        recipient = selection.user
        PayoutPreparationService.prepare(selection.id)

        api_client.force_authenticate(user=recipient)
        url = reverse("my-payout-status")
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["status"] == "READY"

    def test_no_payout_intent_returns_null(self, api_client, finalized_round_with_winner, verified_user):
        round_obj = finalized_round_with_winner
        api_client.force_authenticate(user=verified_user)
        url = reverse("round-payout-status", kwargs={"round_id": round_obj.id})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"] is None
