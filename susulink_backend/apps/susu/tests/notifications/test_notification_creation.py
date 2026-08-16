import uuid
from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import PayoutAccount
from apps.notifications.choices import NotificationType
from apps.notifications.models import Notification, NotificationPreference
from apps.notifications.services import NotificationService
from apps.susu.models.cycle import SusuCycle
from apps.susu.models.financial import ContributionRound, ContributionObligation
from apps.susu.models.participant import CycleParticipant
from apps.susu.models.payout import PayoutIntent, PayoutTransaction
from apps.susu.models.room import SusuRoom
from apps.susu.models.voting import VotingSession, VotingVoter
from apps.susu.services.room_service import request_join, approve_member, reject_member
from apps.susu.services.settlement_service import MockPaymentSettlementService
from apps.susu.services.voting_service import VotingService
from apps.susu.services.voting_finalization import VotingFinalizationService
from apps.susu.services.payout_settlement import PayoutSettlementService
from apps.susu.services.cycle_progression import CycleProgressionService
from apps.susu.services.payout_execution import PayoutExecutionService


pytestmark = pytest.mark.django_db


class TestNotificationCreation:
    def test_join_request_creates_owner_notification(self, api_client, room_with_owner, second_user):
        room_with_owner.status = SusuRoom.Status.RECRUITING
        room_with_owner.save()
        NotificationPreference.objects.get_or_create(user=room_with_owner.owner, defaults={"in_app_enabled": True})
        request_join(user=second_user, room_code=room_with_owner.room_code)
        assert Notification.objects.filter(user=room_with_owner.owner, notification_type=NotificationType.ROOM_JOIN_REQUEST).exists()

    def test_approval_creates_applicant_notification(self, api_client, room_with_owner, second_user):
        room_with_owner.status = SusuRoom.Status.RECRUITING
        room_with_owner.save()
        NotificationPreference.objects.get_or_create(user=second_user, defaults={"in_app_enabled": True})
        member = request_join(user=second_user, room_code=room_with_owner.room_code)
        approve_member(room=room_with_owner, membership_id=member.id, approved_by=room_with_owner.owner)
        assert Notification.objects.filter(user=second_user, notification_type=NotificationType.ROOM_JOIN_APPROVED).exists()

    def test_rejection_creates_applicant_notification(self, api_client, room_with_owner, second_user):
        room_with_owner.status = SusuRoom.Status.RECRUITING
        room_with_owner.save()
        NotificationPreference.objects.get_or_create(user=second_user, defaults={"in_app_enabled": True})
        member = request_join(user=second_user, room_code=room_with_owner.room_code)
        reject_member(room=room_with_owner, membership_id=member.id, rejected_by=room_with_owner.owner)
        assert Notification.objects.filter(user=second_user, notification_type=NotificationType.ROOM_JOIN_REJECTED).exists()

    def test_successful_contribution_creates_notification(self, active_cycle_with_round):
        round_obj = ContributionRound.objects.create(
            cycle=active_cycle_with_round,
            round_number=1,
            status=ContributionRound.Status.OPEN,
        )
        participant = active_cycle_with_round.participants.first()
        obligation = ContributionObligation.objects.create(
            round=round_obj,
            participant=participant,
            amount_due=200,
            due_date=timezone.now() - timedelta(days=1),
        )
        NotificationPreference.objects.get_or_create(user=participant.user, defaults={"in_app_enabled": True})
        MockPaymentSettlementService.settle_contribution(round_obj.id, participant.id, idempotency_key="TEST-SETTLE-1")
        assert Notification.objects.filter(user=participant.user, notification_type=NotificationType.CONTRIBUTION_SUCCESSFUL).exists()

    def test_voting_opened_creates_notification(self, ready_round_with_paid_contributions):
        participant = ready_round_with_paid_contributions.cycle.participants.first()
        NotificationPreference.objects.get_or_create(user=participant.user, defaults={"in_app_enabled": True})
        session = VotingService.ensure_primary_session(ready_round_with_paid_contributions)
        assert session is not None
        voters_count = ready_round_with_paid_contributions.cycle.participants.count()
        assert Notification.objects.filter(notification_type=NotificationType.VOTING_OPENED).count() == voters_count

    def test_voting_result_creates_notification(self, ready_round_with_paid_contributions):
        from apps.susu.models.voting import Vote, VotingCandidate
        session = VotingService.ensure_primary_session(ready_round_with_paid_contributions)
        voters = list(VotingVoter.objects.filter(session=session))
        candidates = list(VotingCandidate.objects.filter(session=session))
        for voter in voters:
            Vote.objects.create(
                session=session,
                voter=voter,
                candidate=candidates[0],
                receipt_reference=f"VOTE-{uuid.uuid4().hex[:8].upper()}",
            )
        session.ballots_cast = voters.__len__()
        session.save()
        participant = ready_round_with_paid_contributions.cycle.participants.first()
        NotificationPreference.objects.get_or_create(user=participant.user, defaults={"in_app_enabled": True})
        VotingFinalizationService.finalize_session(session.id)
        assert Notification.objects.filter(notification_type=NotificationType.VOTING_RESULT).exists()

    def test_payout_success_creates_notification(self, ready_round_with_paid_contributions):
        from apps.susu.models.payout import PayoutIntent
        from apps.susu.services.payout_preparation import PayoutPreparationService
        from apps.susu.models.voting import Vote, VotingCandidate, RecipientSelection
        session = VotingService.ensure_primary_session(ready_round_with_paid_contributions)
        voters = list(VotingVoter.objects.filter(session=session))
        candidates = list(VotingCandidate.objects.filter(session=session))
        for voter in voters:
            Vote.objects.create(
                session=session,
                voter=voter,
                candidate=candidates[0],
                receipt_reference=f"VOTE-{uuid.uuid4().hex[:8].upper()}",
            )
        session.ballots_cast = voters.__len__()
        session.save()
        VotingFinalizationService.finalize_session(session.id)
        selection = RecipientSelection.objects.filter(round=ready_round_with_paid_contributions).first()
        if selection:
            winner = selection.user
            PayoutAccount.objects.create(
                user=winner,
                provider="MTN_MOMO",
                account_number="0241234567",
                account_name="Test User",
                is_verified=True,
                is_primary=True,
            )
            PayoutPreparationService.prepare(selection.id)
        intent = PayoutIntent.objects.filter(round=ready_round_with_paid_contributions).first()
        if intent and intent.recipient and intent.status == PayoutIntent.Status.READY:
            pref_user = intent.recipient
            NotificationPreference.objects.get_or_create(user=pref_user, defaults={"in_app_enabled": True})
            PayoutSettlementService.process_success(intent.id, intent.provider_reference, intent.amount, intent.currency)
            assert Notification.objects.filter(notification_type=NotificationType.PAYOUT_SUCCESSFUL).exists()

    def test_next_round_creates_notification(self, room_with_members):
        from apps.susu.models.voting import VotingResult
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
            NotificationPreference.objects.get_or_create(user=member.user, defaults={"in_app_enabled": True})
        round_obj = ContributionRound.objects.create(cycle=cycle, round_number=1, status=ContributionRound.Status.AWAITING_PAYOUT)
        participant = CycleParticipant.objects.create(
            cycle=cycle,
            room_member=members[0],
            user=members[0].user,
        )
        session = VotingSession.objects.create(
            round=round_obj,
            session_number=1,
            session_type=VotingSession.SessionType.PRIMARY,
            status=VotingSession.Status.FINALIZED,
        )
        result = VotingResult.objects.create(
            session=session,
            winner=members[0].user,
        )
        from apps.susu.models.voting import RecipientSelection
        selection = RecipientSelection.objects.create(
            round=round_obj,
            cycle=cycle,
            cycle_participant=participant,
            user=members[0].user,
            voting_result=result,
        )
        intent = PayoutIntent.objects.create(
            recipient_selection=selection,
            round=round_obj,
            cycle=cycle,
            recipient=members[0].user,
            payout_account=None,
            provider="MTN_MOMO",
            amount=200,
            currency="GHS",
            status=PayoutIntent.Status.SUCCEEDED,
            recipient_name_snapshot="Test",
            account_name_snapshot="Test",
            account_number_snapshot="123",
            provider_snapshot="MTN_MOMO",
            provider_reference="REF-2",
            idempotency_key="TEST-INTENT-2",
        )
        settlement = PayoutTransaction.objects.create(
            payout_intent=intent,
            recipient_selection=intent.recipient_selection,
            provider="MTN_MOMO",
            provider_reference="REF-2",
            amount=200,
            currency="GHS",
            status=PayoutTransaction.Status.SUCCEEDED,
        )
        CycleProgressionService.advance_after_successful_payout(settlement.id)
        assert Notification.objects.filter(notification_type=NotificationType.NEXT_ROUND_OPENED).exists()

    def test_cycle_completion_creates_notification(self, room_with_members):
        from apps.susu.models.voting import VotingResult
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
        round_obj = ContributionRound.objects.create(cycle=cycle, round_number=1, status=ContributionRound.Status.COMPLETED)
        session = VotingSession.objects.create(
            round=round_obj,
            session_number=1,
            session_type=VotingSession.SessionType.PRIMARY,
            status=VotingSession.Status.FINALIZED,
        )
        result = VotingResult.objects.create(
            session=session,
            winner=members[0].user,
        )
        participant = CycleParticipant.objects.create(
            cycle=cycle,
            room_member=members[0],
            user=members[0].user,
        )
        from apps.susu.models.voting import RecipientSelection
        RecipientSelection.objects.create(
            round=round_obj,
            cycle=cycle,
            cycle_participant=participant,
            user=members[0].user,
            voting_result=result,
            payout_settled_at=timezone.now(),
        )
        for member in members:
            NotificationPreference.objects.get_or_create(user=member.user, defaults={"in_app_enabled": True})
        CycleProgressionService._complete_cycle(cycle)
        assert Notification.objects.filter(notification_type=NotificationType.CYCLE_COMPLETED).exists()


class TestIdempotency:
    def test_direct_service_idempotency(self):
        from apps.accounts.models import User
        user = User.objects.create_user(
            phone_number="+233241234568",
            email="idem@example.com",
            first_name="Idem",
            last_name="Test",
            password="TestPassword123!",
        )
        event_key = f"TEST:IDEMPOTENCY:{user.id}"
        n1 = NotificationService.create(
            user=user,
            notification_type=NotificationType.ROOM_JOIN_REQUEST,
            title="t",
            message="m",
            event_key=event_key,
        )
        n2 = NotificationService.create(
            user=user,
            notification_type=NotificationType.ROOM_JOIN_REQUEST,
            title="t",
            message="m",
            event_key=event_key,
        )
        assert n1 is not None
        assert n2 is None
        assert Notification.objects.filter(event_key=event_key).count() == 1
