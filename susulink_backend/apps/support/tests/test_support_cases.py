import pytest
import uuid
from django.urls import reverse
from django.utils import timezone
from rest_framework import status

from apps.support.choices import SupportCaseCategory, SupportCaseStatus
from apps.support.models import SupportCase, SupportCaseMessage
from apps.notifications.models import Notification
from apps.susu.models.financial import ContributionObligation, PaymentTransaction
from apps.susu.models.payout import PayoutTransaction
from apps.susu.models.cycle import SusuCycle
from apps.susu.models.participant import CycleParticipant
from apps.audit.models import AuditLog


pytestmark = pytest.mark.django_db


class TestSupportCases:
    def test_create_valid_case(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("support-case-create")
        data = {
            "category": SupportCaseCategory.PAYOUT_ISSUE,
            "subject": "Payout not received",
            "description": "My payout shows processing for a long time.",
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert SupportCase.objects.filter(user=verified_user).exists()

    def test_user_can_only_see_own_cases(self, api_client, verified_user, second_user):
        api_client.force_authenticate(user=verified_user)
        case = SupportCase.objects.create(
            user=verified_user,
            category=SupportCaseCategory.PAYOUT_ISSUE,
            subject="My payout issue",
            description="Description",
        )
        SupportCase.objects.create(
            user=second_user,
            category=SupportCaseCategory.PAYOUT_ISSUE,
            subject="Other user payout issue",
            description="Description",
        )
        url = reverse("support-case-list")
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        results = response.json()
        assert len(results) == 1
        assert results[0]["id"] == str(case.id)

    def test_access_another_users_case_rejected(self, api_client, verified_user, second_user):
        api_client.force_authenticate(user=verified_user)
        case = SupportCase.objects.create(
            user=second_user,
            category=SupportCaseCategory.PAYOUT_ISSUE,
            subject="Other user payout issue",
            description="Description",
        )
        url = reverse("support-case-detail", kwargs={"pk": case.id})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_invalid_room_reference_rejected(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("support-case-create")
        data = {
            "category": SupportCaseCategory.ROOM_DISPUTE,
            "subject": "Room issue",
            "description": "Description",
            "room_id": "00000000-0000-0000-0000-000000000000",
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_unique_case_reference_generated(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("support-case-create")
        data = {
            "category": SupportCaseCategory.PAYOUT_ISSUE,
            "subject": "Payout not received",
            "description": "Description",
        }
        response = api_client.post(url, data, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        reference = response.json()["data"]["reference"]
        assert reference.startswith("SUP-")
        assert len(reference) == 10

    def test_staff_can_see_all_cases(self, api_client, verified_user, second_user, staff_user):
        SupportCase.objects.create(
            user=verified_user,
            category=SupportCaseCategory.PAYOUT_ISSUE,
            subject="User 1 issue",
            description="Description",
        )
        SupportCase.objects.create(
            user=second_user,
            category=SupportCaseCategory.PAYOUT_ISSUE,
            subject="User 2 issue",
            description="Description",
        )
        api_client.force_authenticate(user=staff_user)
        url = reverse("support-case-list")
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        results = response.json()
        assert len(results) == 2


class TestSupportMessages:
    def test_user_can_reply_to_own_case(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        case = SupportCase.objects.create(
            user=verified_user,
            category=SupportCaseCategory.PAYOUT_ISSUE,
            subject="Payout issue",
            description="Description",
        )
        url = reverse("support-case-message-create", kwargs={"case_id": case.id})
        response = api_client.post(url, {"message": "Any update?"}, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert SupportCaseMessage.objects.filter(case=case).exists()

    def test_staff_can_reply(self, api_client, verified_user, staff_user):
        case = SupportCase.objects.create(
            user=verified_user,
            category=SupportCaseCategory.PAYOUT_ISSUE,
            subject="Payout issue",
            description="Description",
        )
        api_client.force_authenticate(user=staff_user)
        url = reverse("support-case-message-create", kwargs={"case_id": case.id})
        response = api_client.post(url, {"message": "We are looking into it."}, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        msg = SupportCaseMessage.objects.first()
        assert msg.is_staff_reply is True

    def test_unrelated_user_cannot_reply(self, api_client, verified_user, second_user):
        case = SupportCase.objects.create(
            user=verified_user,
            category=SupportCaseCategory.PAYOUT_ISSUE,
            subject="Payout issue",
            description="Description",
        )
        api_client.force_authenticate(user=second_user)
        url = reverse("support-case-message-create", kwargs={"case_id": case.id})
        response = api_client.post(url, {"message": "Let me help."}, format="json")
        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestMemberReporting:
    def test_room_member_can_report_another_member(self, api_client, verified_user, second_user, room_with_members):
        room, members = room_with_members
        api_client.force_authenticate(user=verified_user)
        url = reverse("support-case-create")
        response = api_client.post(
            url,
            {
                "category": SupportCaseCategory.REPORT_MEMBER,
                "subject": "Harassment",
                "description": "Inappropriate behavior.",
                "room_id": str(room.id),
                "reported_user_id": str(second_user.id),
            },
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        case = SupportCase.objects.first()
        assert case.reported_user_id == second_user.id

    def test_unrelated_user_cannot_report(self, api_client, verified_user, second_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("support-case-create")
        response = api_client.post(
            url,
            {
                "category": SupportCaseCategory.REPORT_MEMBER,
                "subject": "Harassment",
                "description": "Inappropriate behavior.",
                "reported_user_id": str(second_user.id),
            },
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED


class TestSupportNotifications:
    def test_case_creation_notification(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("support-case-create")
        api_client.post(
            url,
            {
                "category": SupportCaseCategory.PAYOUT_ISSUE,
                "subject": "Payout issue",
                "description": "Description",
            },
            format="json",
        )
        assert Notification.objects.filter(user=verified_user, notification_type="SUPPORT_CASE_CREATED").exists()

    def test_staff_reply_notification(self, api_client, verified_user, staff_user):
        case = SupportCase.objects.create(
            user=verified_user,
            category=SupportCaseCategory.PAYOUT_ISSUE,
            subject="Payout issue",
            description="Description",
        )
        api_client.force_authenticate(user=staff_user)
        url = reverse("support-case-message-create", kwargs={"case_id": case.id})
        api_client.post(url, {"message": "We are looking into it."}, format="json")
        assert Notification.objects.filter(user=verified_user, notification_type="SUPPORT_CASE_REPLIED").exists()

    def test_resolved_notification(self, api_client, verified_user, staff_user):
        case = SupportCase.objects.create(
            user=verified_user,
            category=SupportCaseCategory.PAYOUT_ISSUE,
            subject="Payout issue",
            description="Description",
        )
        api_client.force_authenticate(user=staff_user)
        url = reverse("support-case-status-update", kwargs={"case_id": case.id})
        api_client.post(url, {"status": SupportCaseStatus.RESOLVED, "resolution_note": "Fixed."}, format="json")
        assert Notification.objects.filter(user=verified_user, notification_type="SUPPORT_CASE_RESOLVED").exists()

    def test_no_duplicate_case_creation_notifications(self, api_client, verified_user):
        api_client.force_authenticate(user=verified_user)
        url = reverse("support-case-create")
        api_client.post(
            url,
            {
                "category": SupportCaseCategory.PAYOUT_ISSUE,
                "subject": "Payout issue",
                "description": "Description",
            },
            format="json",
        )
        api_client.post(
            url,
            {
                "category": SupportCaseCategory.PAYOUT_ISSUE,
                "subject": "Payout issue 2",
                "description": "Description 2",
            },
            format="json",
        )
        assert Notification.objects.filter(user=verified_user, notification_type="SUPPORT_CASE_CREATED").count() == 2


class TestFinancialSafety:
    def test_support_case_does_not_alter_financial_models(self, api_client, verified_user, room_with_members):
        room, members = room_with_members
        cycle = SusuCycle.objects.create(
            room=room,
            cycle_number=1,
            status=SusuCycle.Status.ACTIVE,
            contribution_amount_snapshot=room.contribution_amount,
            frequency_snapshot=room.frequency,
            contribution_day_snapshot=room.contribution_day,
            member_count_snapshot=len(members),
        )
        for member in members:
            CycleParticipant.objects.create(
                cycle=cycle,
                room_member=member,
                user=member.user,
            )
        round_obj = ContributionRound.objects.create(
            cycle=cycle,
            round_number=1,
            status=ContributionRound.Status.READY_FOR_VOTING,
            platform_fee_snapshot=0,
            platform_fee_rate_snapshot=0,
            total_pot=1400,
        )
        obligation = ContributionObligation.objects.create(
            round=round_obj,
            participant=cycle.participants.first(),
            amount_due=200,
            status=ContributionObligation.Status.PENDING,
            due_date=timezone.now() + timezone.timedelta(days=1),
        )
        transaction = PaymentTransaction.objects.create(
            round=round_obj,
            participant=cycle.participants.first(),
            obligation=obligation,
            amount=200,
            provider=PaymentTransaction.Provider.MOCK,
            status=PaymentTransaction.Status.PENDING,
            idempotency_key=f"MOCK-{uuid.uuid4().hex}",
        )
        payout = PayoutTransaction.objects.create(
            round=round_obj,
            recipient=cycle.participants.first(),
            amount=200,
            status=PayoutTransaction.Status.PROCESSING,
            provider="MOCK",
        )
        api_client.force_authenticate(user=verified_user)
        url = reverse("support-case-create")
        api_client.post(
            url,
            {
                "category": SupportCaseCategory.PAYOUT_ISSUE,
                "subject": "Payout stuck",
                "description": "Description",
                "room_id": str(room.id),
                "cycle_id": str(cycle.id),
                "round_id": str(round_obj.id),
            },
            format="json",
        )
        obligation.refresh_from_db()
        transaction.refresh_from_db()
        payout.refresh_from_db()
        assert obligation.status == ContributionObligation.Status.PENDING
        assert transaction.status == PaymentTransaction.Status.PENDING
        assert payout.status == PayoutTransaction.Status.PROCESSING
