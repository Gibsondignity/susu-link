import logging

from celery import shared_task
from django.utils import timezone

from apps.susu.models.financial import ContributionRound
from apps.susu.models.payout import PayoutTransaction
from apps.susu.models.voting import VotingSession
from apps.susu.services.voting_finalization import VotingFinalizationService
from apps.susu.services.voting_service import VotingService

logger = logging.getLogger(__name__)


@shared_task
def finalize_due_voting_sessions():
    now = timezone.now()
    sessions = VotingSession.objects.filter(status=VotingSession.Status.OPEN, closes_at__lte=now).select_for_update()
    finalized = 0
    for session in sessions:
        try:
            VotingFinalizationService.finalize_session(session.id)
            finalized += 1
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to finalize session %s: %s", session.id, exc)
    return finalized


@shared_task
def ensure_voting_sessions():
    rounds = ContributionRound.objects.filter(status=ContributionRound.Status.READY_FOR_VOTING)
    created = 0
    for round_obj in rounds:
        if not VotingSession.objects.filter(round=round_obj).exists():
            try:
                VotingService.ensure_primary_session(round_obj)
                created += 1
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to create voting session for round %s: %s", round_obj.id, exc)
    return created


@shared_task
def advance_completed_payout_rounds():
    from apps.susu.models.payout import PayoutIntent
    from apps.susu.services.cycle_progression import CycleProgressionService

    intents = PayoutIntent.objects.filter(
        status=PayoutIntent.Status.SUCCEEDED,
        round__status=ContributionRound.Status.AWAITING_PAYOUT,
    ).select_related("round__cycle", "recipient_selection")

    advanced = 0
    for intent in intents:
        settlement = intent.settlements.filter(status=PayoutTransaction.Status.SUCCEEDED).first()
        if not settlement:
            continue
        try:
            CycleProgressionService.advance_after_successful_payout(settlement.id)
            advanced += 1
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to advance round %s: %s", intent.round_id, exc)
    return advanced
