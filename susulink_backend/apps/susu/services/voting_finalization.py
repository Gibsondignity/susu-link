import hashlib
import logging

from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from apps.audit.services import record_audit
from apps.notifications.choices import NotificationType
from apps.notifications.services import NotificationService
from apps.susu.constants import VotingPolicy
from apps.susu.models.financial import ContributionRound
from apps.susu.models.participant import CycleParticipant
from apps.susu.models.voting import (
    RecipientSelection,
    Vote,
    VotingCandidate,
    VotingCandidateResult,
    VotingResult,
    VotingSession,
    VotingVoter,
)
from apps.susu.services.voting_service import TieBreakerService, VotingService

logger = logging.getLogger(__name__)


class VotingFinalizationService:
    @staticmethod
    def _compute_result_digest(result_data):
        raw = "|".join([
            str(result_data.get("session_id", "")),
            ",".join([f"{c['id']}:{c['votes']}" for c in result_data.get("candidate_results", [])]),
            str(result_data.get("total_ballots", 0)),
            str(result_data.get("eligible_voters", 0)),
            str(result_data.get("quorum_required", 0)),
            str(result_data.get("quorum_met", False)),
            str(result_data.get("is_tie", False)),
            result_data.get("winner_id", "") or "",
            result_data.get("tie_break_input_digest", "") or "",
        ])
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def _compute_ballot_digest(session):
        ballots = Vote.objects.filter(session=session).order_by("id").values_list("id", "candidate_id", "voter_id")
        raw = "|".join([f"{b[0]}:{b[1]}:{b[2]}" for b in ballots])
        return hashlib.sha256(raw.encode("utf-8")).hexdigest() if raw else hashlib.sha256(b"").hexdigest()

    @staticmethod
    def _create_candidate_results(result, vote_counts):
        rank = 1
        for candidate_id, votes in sorted(vote_counts.items(), key=lambda x: (-x[1], x[0])):
            candidate = VotingCandidate.objects.get(id=candidate_id)
            VotingCandidateResult.objects.create(
                result=result,
                candidate=candidate,
                vote_count=votes,
                rank=rank,
            )
            rank += 1

    @staticmethod
    def _create_runoff_session(primary_session, tied_candidate_ids):
        with transaction.atomic():
            runoff_number = primary_session.session_number + 1
            parent = primary_session
            if primary_session.parent_session:
                parent = primary_session.parent_session

            runoff = VotingSession.objects.create(
                round=primary_session.round,
                session_number=runoff_number,
                session_type=VotingSession.SessionType.RUNOFF,
                parent_session=parent,
                status=VotingSession.Status.PENDING,
            )

            tied_candidates = VotingCandidate.objects.filter(id__in=tied_candidate_ids).select_related("user", "cycle_participant")
            eligible_voters = VotingVoter.objects.filter(session=primary_session).select_related("cycle_participant", "user")

            voter_objs = []
            for v in eligible_voters:
                voter_objs.append(
                    VotingVoter(
                        session=runoff,
                        cycle_participant=v.cycle_participant,
                        user=v.user,
                    )
                )
            VotingVoter.objects.bulk_create(voter_objs)

            candidate_objs = []
            for c in tied_candidates:
                candidate_objs.append(
                    VotingCandidate(
                        session=runoff,
                        cycle_participant=c.cycle_participant,
                        user=c.user,
                        display_name_snapshot=c.display_name_snapshot,
                        verification_status_snapshot=c.verification_status_snapshot,
                    )
                )
            VotingCandidate.objects.bulk_create(candidate_objs)

            quorum_required = VotingService._calculate_quorum(len(voter_objs))
            deadline = VotingService._calculate_deadline()

            runoff.eligible_voter_count = len(voter_objs)
            runoff.candidate_count = len(candidate_objs)
            runoff.quorum_required = quorum_required
            runoff.closes_at = deadline
            runoff.status = VotingSession.Status.OPEN
            runoff.opened_at = timezone.now()
            runoff.save()

            record_audit(
                actor=None,
                action="VOTING_RUNOFF_CREATED",
                resource_type="VotingSession",
                resource_id=str(runoff.id),
                metadata={
                    "round_id": str(primary_session.round_id),
                    "parent_session_id": str(primary_session.id),
                    "tied_candidates": [str(c) for c in tied_candidate_ids],
                    "session_number": runoff.session_number,
                },
            )
            return runoff

    @staticmethod
    def finalize_session(session_id):
        with transaction.atomic():
            session = VotingSession.objects.select_for_update().get(id=session_id)

            if session.status in (VotingSession.Status.FINALIZED, VotingSession.Status.SUPERSEDED, VotingSession.Status.CANCELLED):
                raise ValueError("Session already finalized or cancelled.")

            if session.status == VotingSession.Status.NO_QUORUM:
                raise ValueError("Session already marked as NO_QUORUM.")

            if session.status != VotingSession.Status.OPEN:
                raise ValueError("Session is not open for finalization.")

            now = timezone.now()
            vote_counts = Vote.objects.filter(session=session).values("candidate").annotate(total=Count("id"))
            counts = {vc["candidate"]: vc["total"] for vc in vote_counts}

            quorum_met = session.ballots_cast >= session.quorum_required

            if not quorum_met:
                session.status = VotingSession.Status.NO_QUORUM
                session.finalized_at = now
                session.save()

                record_audit(
                    actor=None,
                    action="VOTING_QUORUM_NOT_MET",
                    resource_type="VotingSession",
                    resource_id=str(session.id),
                    metadata={
                        "round_id": str(session.round_id),
                        "ballots_cast": session.ballots_cast,
                        "quorum_required": session.quorum_required,
                    },
                )
                return None

            max_votes = max(counts.values()) if counts else 0
            tied = [cid for cid, votes in counts.items() if votes == max_votes]

            winner_id = None
            is_tie = len(tied) > 1
            tie_break_method = ""
            tie_break_input_digest = ""

            if is_tie:
                record_audit(
                    actor=None,
                    action="VOTING_TIE_DETECTED",
                    resource_type="VotingSession",
                    resource_id=str(session.id),
                    metadata={
                        "round_id": str(session.round_id),
                        "tied_candidates": [str(c) for c in tied],
                        "vote_count": max_votes,
                    },
                )

                if session.session_number > VotingPolicy.MAX_RUNOFFS:
                    winner_id, tie_break_input_digest = TieBreakerService.deterministic_tie_break(
                        session, tied, VotingFinalizationService._compute_ballot_digest(session)
                    )
                    tie_break_method = "DETERMINISTIC_CRYPTOGRAPHIC_TIE_BREAK"
                    is_tie = False
                else:
                    session.status = VotingSession.Status.SUPERSEDED
                    session.finalized_at = now
                    session.save()
                    runoff = VotingFinalizationService._create_runoff_session(session, tied)
                    return runoff
            else:
                winner_id = tied[0] if tied else None

            winner_user = None
            if winner_id:
                candidate = VotingCandidate.objects.get(id=winner_id)
                winner_user = candidate.user

            result_data = {
                "session_id": str(session.id),
                "candidate_results": [{"id": str(cid), "votes": v} for cid, v in sorted(counts.items(), key=lambda x: (-x[1], x[0]))],
                "total_ballots": session.ballots_cast,
                "eligible_voters": session.eligible_voter_count,
                "quorum_required": session.quorum_required,
                "quorum_met": quorum_met,
                "is_tie": is_tie,
                "winner_id": str(winner_user.id) if winner_user else "",
                "tie_break_input_digest": tie_break_input_digest,
            }
            result_digest = VotingFinalizationService._compute_result_digest(result_data)

            result = VotingResult.objects.create(
                session=session,
                winner=winner_user,
                total_ballots=session.ballots_cast,
                eligible_voters=session.eligible_voter_count,
                quorum_required=session.quorum_required,
                quorum_met=quorum_met,
                is_tie=is_tie,
                tie_break_method=tie_break_method,
                tie_break_input_digest=tie_break_input_digest,
                result_digest=result_digest,
                finalized_at=now,
            )

            VotingFinalizationService._create_candidate_results(result, counts)

            session.status = VotingSession.Status.FINALIZED
            session.finalized_at = now
            session.result_digest = result_digest
            session.save()

            round_obj = session.round
            if winner_user:
                selection_method = RecipientSelection.SelectionMethod.VOTE
                if is_tie and tie_break_method:
                    selection_method = RecipientSelection.SelectionMethod.TIE_BREAK
                elif session.session_type == VotingSession.SessionType.RUNOFF:
                    selection_method = RecipientSelection.SelectionMethod.RUNOFF

                participant = CycleParticipant.objects.get(
                    cycle=round_obj.cycle,
                    user=winner_user,
                )
                RecipientSelection.objects.create(
                    round=round_obj,
                    cycle=round_obj.cycle,
                    cycle_participant=participant,
                    user=winner_user,
                    voting_result=result,
                    selection_method=selection_method,
                    selected_at=now,
                )
                round_obj.status = ContributionRound.Status.AWAITING_PAYOUT
            else:
                round_obj.status = ContributionRound.Status.VOTING

            round_obj.save()

            record_audit(
                actor=None,
                action="VOTING_SESSION_FINALIZED",
                resource_type="VotingSession",
                resource_id=str(session.id),
                metadata={
                    "round_id": str(round_obj.id),
                    "result_id": str(result.id),
                    "winner_id": str(winner_user.id) if winner_user else None,
                    "is_tie": is_tie,
                    "tie_break_method": tie_break_method,
                },
            )

            if winner_user:
                record_audit(
                    actor=None,
                    action="RECIPIENT_SELECTED",
                    resource_type="RecipientSelection",
                    resource_id=str(RecipientSelection.objects.filter(round=round_obj).first().id),
                    metadata={
                        "round_id": str(round_obj.id),
                        "user_id": str(winner_user.id),
                        "selection_method": selection_method,
                    },
                )

                room_name = round_obj.cycle.room.name
                winner_name = winner_user.full_name or winner_user.phone_number
                for voter in VotingVoter.objects.filter(session=session).select_related("user"):
                    NotificationService.create(
                        user=voter.user,
                        notification_type=NotificationType.VOTING_RESULT,
                        title="Voting result",
                        message=f"{winner_name} was selected to receive the Round {round_obj.round_number} pot in {room_name}.",
                        data={
                            "room_id": str(round_obj.cycle.room_id),
                            "cycle_id": str(round_obj.cycle_id),
                            "round_id": str(round_obj.id),
                        },
                        event_key=f"VOTING_RESULT:{result.id}:{voter.user_id}",
                    )

            return result
