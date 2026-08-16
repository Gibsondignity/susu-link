from unittest.mock import patch

import pytest
import uuid
from django.utils import timezone

from apps.notifications.choices import NotificationType
from apps.notifications.models import Notification, NotificationPreference
from apps.accounts.models import User
from apps.susu.models.financial import ContributionObligation, ContributionRound
from apps.susu.models.room import SusuRoom
from apps.susu.models.voting import VotingVoter
from apps.susu.services.room_service import request_join
from apps.susu.services.voting_service import VotingService
from apps.susu.services.voting_finalization import VotingFinalizationService


pytestmark = pytest.mark.django_db


class TestNotificationPreferences:
    def test_preference_created_on_access(self, verified_user):
        pref = NotificationPreference.objects.get_or_create(user=verified_user)[0]
        assert pref.in_app_enabled is True
        assert pref.contribution_reminders is True

    def test_disabled_contribution_reminders_skips(self, room_with_owner, second_user):
        room_with_owner.status = SusuRoom.Status.RECRUITING
        room_with_owner.save()
        NotificationPreference.objects.create(user=second_user, contribution_reminders=False, in_app_enabled=True)
        request_join(user=second_user, room_code=room_with_owner.room_code)
        assert not Notification.objects.filter(user=second_user).exists()

    def test_disabled_voting_notifications_skips(self, ready_round_with_paid_contributions):
        participant = ready_round_with_paid_contributions.cycle.participants.first()
        NotificationPreference.objects.create(user=participant.user, voting_notifications=False, in_app_enabled=True)
        VotingService.ensure_primary_session(ready_round_with_paid_contributions)
        assert not Notification.objects.filter(user=participant.user, notification_type=NotificationType.VOTING_OPENED).exists()

    def test_disabled_payout_notifications_skips_direct(self, verified_user):
        NotificationPreference.objects.create(user=verified_user, payout_notifications=False, in_app_enabled=True)
        from apps.notifications.services import NotificationService
        notification = NotificationService.create(
            user=verified_user,
            notification_type=NotificationType.PAYOUT_SUCCESSFUL,
            title="t",
            message="m",
        )
        assert notification is None


class TestReminderTasks:
    def test_contribution_reminder_created(self, active_cycle_with_round):
        from apps.notifications.tasks import send_contribution_reminders
        round_obj = ContributionRound.objects.create(
            cycle=active_cycle_with_round,
            round_number=1,
            status=ContributionRound.Status.OPEN,
        )
        participant = active_cycle_with_round.participants.first()
        ContributionObligation.objects.create(
            round=round_obj,
            participant=participant,
            amount_due=200,
            due_date=timezone.now() + timezone.timedelta(hours=12),
        )
        pref, _ = NotificationPreference.objects.get_or_create(user=participant.user, defaults={"in_app_enabled": True})
        pref.contribution_reminders = True
        pref.save()
        with patch("django.conf.settings.CONTRIBUTION_REMINDER_HOURS", 24):
            send_contribution_reminders()
        assert Notification.objects.filter(user=participant.user, notification_type=NotificationType.CONTRIBUTION_REMINDER).exists()

    def test_no_contribution_reminder_for_paid_obligation(self, active_cycle_with_round):
        from apps.notifications.tasks import send_contribution_reminders
        round_obj = ContributionRound.objects.create(
            cycle=active_cycle_with_round,
            round_number=1,
            status=ContributionRound.Status.OPEN,
        )
        participant = active_cycle_with_round.participants.first()
        ContributionObligation.objects.create(
            round=round_obj,
            participant=participant,
            amount_due=200,
            due_date=timezone.now() + timezone.timedelta(hours=12),
            status=ContributionObligation.Status.PAID,
        )
        pref, _ = NotificationPreference.objects.get_or_create(user=participant.user, defaults={"in_app_enabled": True})
        pref.contribution_reminders = True
        pref.save()
        with patch("django.conf.settings.CONTRIBUTION_REMINDER_HOURS", 24):
            send_contribution_reminders()
        assert not Notification.objects.filter(user=participant.user, notification_type=NotificationType.CONTRIBUTION_REMINDER).exists()

    def test_voting_reminder_sent_only_to_non_voters(self, ready_round_with_paid_contributions):
        from apps.notifications.tasks import send_voting_reminders
        from apps.susu.models.voting import Vote
        session = VotingService.ensure_primary_session(ready_round_with_paid_contributions)
        voter = VotingVoter.objects.filter(session=session).first()
        pref, _ = NotificationPreference.objects.get_or_create(user=voter.user, defaults={"in_app_enabled": True})
        pref.voting_notifications = True
        pref.save()
        with patch("django.conf.settings.VOTING_REMINDER_HOURS", 6):
            send_voting_reminders()
        assert Notification.objects.filter(user=voter.user, notification_type=NotificationType.VOTING_REMINDER).exists()

    def test_no_voting_reminder_after_closing(self, ready_round_with_paid_contributions):
        from apps.notifications.tasks import send_voting_reminders
        session = VotingService.ensure_primary_session(ready_round_with_paid_contributions)
        session.closes_at = timezone.now() - timezone.timedelta(minutes=1)
        session.save()
        voter = VotingVoter.objects.filter(session=session).first()
        pref, _ = NotificationPreference.objects.get_or_create(user=voter.user, defaults={"in_app_enabled": True})
        pref.voting_notifications = True
        pref.save()
        with patch("django.conf.settings.VOTING_REMINDER_HOURS", 6):
            send_voting_reminders()
        assert not Notification.objects.filter(user=voter.user, notification_type=NotificationType.VOTING_REMINDER).exists()
