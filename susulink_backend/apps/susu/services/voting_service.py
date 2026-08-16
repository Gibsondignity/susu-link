import hashlib
import logging

from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit
from apps.notifications.choices import NotificationType
from apps.notifications.services import NotificationService
from apps.susu.constants import VotingPolicy
from apps.susu.models.financial import ContributionObligation, ContributionRound
from apps.susu.models.participant import CycleParticipant
from apps.susu.models.voting import (
    RecipientSelection,
    VotingCandidate,
    VotingSession,
    VotingVoter,
)

logger = logging.getLogger(__name__)


class VotingService:
    @staticmethod
    def _calculate_quorum(eligible_voter_count):
        return (eligible_voter_count // VotingPolicy.QUORUM_DENOMINATOR) + VotingPolicy.QUORUM_OFFSET

    @staticmethod
    def _calculate_deadline():
        return timezone.now() + timezone.timedelta(minutes=VotingPolicy.VOTING_WINDOW_MINUTES)

    @staticmethod
    def _get_eligible_voters(round_obj):
        obligations = ContributionObligation.objects.filter(
            round=round_obj,
            status=ContributionObligation.Status.PAID,
        ).values_list("participant_id", flat=True)
        participants = CycleParticipant.objects.filter(
            cycle=round_obj.cycle,
            id__in=obligations,
        ).select_related("user")
        return list(participants)

    @staticmethod
    def _get_eligible_candidates(round_obj, participants):
        obligations = ContributionObligation.objects.filter(
            round=round_obj,
            status=ContributionObligation.Status.PAID,
            participant__in=participants,
        ).values_list("participant_id", flat=True)

        previous_winners = RecipientSelection.objects.filter(
            cycle=round_obj.cycle,
            payout_settled_at__isnull=False,
        ).values_list("cycle_participant_id", flat=True)

        eligible = []
        for p in participants:
            if p.id in obligations and p.id not in previous_winners:
                eligible.append(p)
        return eligible

    @staticmethod
    def ensure_primary_session(round_obj):
        with transaction.atomic():
            existing = VotingSession.objects.filter(
                round=round_obj,
                session_number=1,
            ).first()
            if existing:
                return existing

            if round_obj.status != ContributionRound.Status.READY_FOR_VOTING:
                return None

            session = VotingSession.objects.create(
                round=round_obj,
                session_number=1,
                session_type=VotingSession.SessionType.PRIMARY,
                status=VotingSession.Status.PENDING,
            )
            eligible_voters = VotingService._get_eligible_voters(round_obj)
            eligible_candidates = VotingService._get_eligible_candidates(round_obj, eligible_voters)

            quorum_required = VotingService._calculate_quorum(len(eligible_voters))
            deadline = VotingService._calculate_deadline()

            voter_objs = []
            for p in eligible_voters:
                voter_objs.append(
                    VotingVoter(
                        session=session,
                        cycle_participant=p,
                        user=p.user,
                    )
                )
            VotingVoter.objects.bulk_create(voter_objs)

            candidate_objs = []
            for p in eligible_candidates:
                candidate_objs.append(
                    VotingCandidate(
                        session=session,
                        cycle_participant=p,
                        user=p.user,
                        display_name_snapshot=p.user.full_name or p.user.phone_number,
                        verification_status_snapshot=getattr(p.user, "identity_verified", False) and "VERIFIED" or "NOT_VERIFIED",
                    )
                )
            VotingCandidate.objects.bulk_create(candidate_objs)

            session.eligible_voter_count = len(voter_objs)
            session.candidate_count = len(candidate_objs)
            session.quorum_required = quorum_required
            session.closes_at = deadline
            session.status = VotingSession.Status.OPEN
            session.opened_at = timezone.now()
            session.save()

            round_obj.status = ContributionRound.Status.VOTING
            round_obj.save()

            for voter in eligible_voters:
                NotificationService.create(
                    user=voter.user,
                    notification_type=NotificationType.VOTING_OPENED,
                    title="Voting now open",
                    message=f"Voting for Round {round_obj.round_number} of {round_obj.cycle.room.name} is now open.",
                    data={
                        "room_id": str(round_obj.cycle.room_id),
                        "cycle_id": str(round_obj.cycle_id),
                        "round_id": str(round_obj.id),
                    },
                    event_key=f"VOTING_OPENED:{session.id}:{voter.user_id}",
                )

            record_audit(
                actor=None,
                action="VOTING_SESSION_OPENED",
                resource_type="VotingSession",
                resource_id=str(session.id),
                metadata={
                    "round_id": str(round_obj.id),
                    "session_number": session.session_number,
                    "eligible_voters": session.eligible_voter_count,
                    "candidates": session.candidate_count,
                    "quorum_required": session.quorum_required,
                    "closes_at": session.closes_at.isoformat(),
                },
            )
            return session

    @staticmethod
    def get_round_voting_status(round_obj):
        session = VotingSession.objects.filter(round=round_obj).order_by("session_number").first()
        if not session:
            return None
        return session


class TieBreakerService:
    @staticmethod
    def compute_canonical_input(session, tied_candidate_ids, ballot_digest):
        sorted_ids = sorted([str(uid) for uid in tied_candidate_ids])
        raw = "|".join([
            str(session.id),
            ballot_digest or "",
            ",".join(sorted_ids),
        ])
        return raw.encode("utf-8")

    @staticmethod
    def deterministic_tie_break(session, tied_candidates, ballot_digest=""):
        canonical = TieBreakerService.compute_canonical_input(session, tied_candidates, ballot_digest)
        digest = hashlib.sha256(canonical).hexdigest()
        winner_index = int(digest, 16) % len(tied_candidates)
        return tied_candidates[winner_index], digest
