import logging
import uuid

from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit
from apps.susu.models.voting import (
    Vote,
    VotingCandidate,
    VotingSession,
    VotingVoter,
    generate_vote_receipt,
)
from apps.susu.services.voting_finalization import VotingFinalizationService

logger = logging.getLogger(__name__)


class VoteSubmissionService:
    @staticmethod
    def submit_vote(session, user, candidate_id, idempotency_key=None):
        with transaction.atomic():
            session = VotingSession.objects.select_for_update().get(id=session.id)
            if session.status != VotingSession.Status.OPEN:
                raise ValueError("Voting is not open.")
            if session.closes_at and timezone.now() > session.closes_at:
                raise ValueError("Voting has ended.")

            voter = VotingVoter.objects.select_for_update().get(session=session, user=user)

            if idempotency_key:
                existing = Vote.objects.filter(session=session, idempotency_key=idempotency_key).first()
                if existing:
                    return existing

            existing_vote = Vote.objects.filter(session=session, voter=voter).first()
            if existing_vote:
                raise ValueError("You have already submitted your vote for this session.")

            candidate = VotingCandidate.objects.select_for_update().get(id=candidate_id, session=session)

            receipt = generate_vote_receipt()
            vote = Vote.objects.create(
                session=session,
                voter=voter,
                candidate=candidate,
                receipt_reference=receipt,
                idempotency_key=idempotency_key or "",
            )

            session.ballots_cast = Vote.objects.filter(session=session).count()
            session.save()

            record_audit(
                actor=user,
                action="VOTE_SUBMITTED",
                resource_type="Vote",
                resource_id=str(vote.id),
                metadata={
                    "session_id": str(session.id),
                    "round_id": str(session.round_id),
                    "receipt": receipt,
                },
            )

            if session.ballots_cast >= session.eligible_voter_count:
                try:
                    VotingFinalizationService.finalize_session(session.id)
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Auto-finalization failed for session %s: %s", session.id, exc)

            return vote
