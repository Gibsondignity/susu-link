import logging

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from apps.notifications.choices import NotificationType
from apps.notifications.services import NotificationService

logger = logging.getLogger(__name__)


@shared_task
def send_contribution_reminders():
    from apps.susu.models.financial import ContributionObligation

    reminder_hours = getattr(settings, "CONTRIBUTION_REMINDER_HOURS", 24)
    now = timezone.now()
    deadline = now + timezone.timedelta(hours=reminder_hours)

    obligations = ContributionObligation.objects.filter(
        status=ContributionObligation.Status.PENDING,
        due_date__lte=deadline,
    ).select_related("participant__user", "round__cycle__room")

    sent = 0
    for obligation in obligations:
        participant = obligation.participant
        user = participant.user
        room = obligation.round.cycle.room
        event_key = f"CONTRIBUTION_REMINDER:{obligation.id}"
        title = f"Contribution due for {room.name}"
        message = f"Your {obligation.amount_due} contribution for {room.name} is due soon."
        notification = NotificationService.create(
            user=user,
            notification_type=NotificationType.CONTRIBUTION_REMINDER,
            title=title,
            message=message,
            data={
                "room_id": str(room.id),
                "cycle_id": str(obligation.round.cycle_id),
                "round_id": str(obligation.round_id),
            },
            event_key=event_key,
        )
        if notification:
            sent += 1

    logger.info("Contribution reminders sent: %d", sent)
    return sent


@shared_task
def send_voting_reminders():
    from apps.susu.models.voting import VotingSession, VotingVoter

    reminder_hours = getattr(settings, "VOTING_REMINDER_HOURS", 6)
    now = timezone.now()
    deadline = now + timezone.timedelta(hours=reminder_hours)

    sessions = VotingSession.objects.filter(
        status=VotingSession.Status.OPEN,
        closes_at__gt=now,
        closes_at__lte=deadline,
    ).select_related("round__cycle__room")

    sent = 0
    for session in sessions:
        voters = VotingVoter.objects.filter(session=session).select_related("user")
        for voter in voters:
            has_voted = session.votes.filter(voter=voter).exists()
            if has_voted:
                continue
            event_key = f"VOTING_REMINDER:{session.id}:{voter.user_id}"
            room_name = session.round.cycle.room.name
            title = f"Voting reminder for {room_name}"
            message = (
                f"Voting for Round {session.round.round_number} of {room_name} is still open. Please cast your vote."
            )
            notification = NotificationService.create(
                user=voter.user,
                notification_type=NotificationType.VOTING_REMINDER,
                title=title,
                message=message,
                data={
                    "room_id": str(session.round.cycle.room_id),
                    "cycle_id": str(session.round.cycle_id),
                    "round_id": str(session.round_id),
                },
                event_key=event_key,
            )
            if notification:
                sent += 1

    logger.info("Voting reminders sent: %d", sent)
    return sent
