import uuid

import pytest
from django.urls import reverse
from rest_framework import status

from apps.susu.models.voting import Vote, VotingCandidate, VotingSession
from apps.susu.services.vote_service import VoteSubmissionService
from apps.susu.services.voting_service import VotingService
from apps.susu.services.voting_finalization import VotingFinalizationService
from apps.susu.tests.conftest import ready_round_with_paid_contributions


@pytest.mark.django_db
class TestTies:
    def test_primary_tie_creates_runoff(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidates = list(VotingCandidate.objects.filter(session=session)[:2])
        voters = list(session.voters.all())
        for voter in voters[:3]:
            VoteSubmissionService.submit_vote(session, voter.user, candidates[0].id)
        for voter in voters[3:6]:
            VoteSubmissionService.submit_vote(session, voter.user, candidates[1].id)
        result = VotingFinalizationService.finalize_session(session.id)
        assert result is not None
        assert result.session_type == VotingSession.SessionType.RUNOFF
        runoff = VotingSession.objects.filter(round=round_obj, session_type=VotingSession.SessionType.RUNOFF).first()
        assert runoff is not None
        assert runoff.candidate_count == 2

    def test_runoff_selects_winner(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidates = list(VotingCandidate.objects.filter(session=session)[:2])
        voters = list(session.voters.all())
        for voter in voters[:3]:
            VoteSubmissionService.submit_vote(session, voter.user, candidates[0].id)
        for voter in voters[3:6]:
            VoteSubmissionService.submit_vote(session, voter.user, candidates[1].id)
        VotingFinalizationService.finalize_session(session.id)
        runoff = VotingSession.objects.get(round=round_obj, session_type=VotingSession.SessionType.RUNOFF)
        runoff_candidates = list(VotingCandidate.objects.filter(session=runoff))
        for voter in runoff.voters.all()[:4]:
            VoteSubmissionService.submit_vote(runoff, voter.user, runoff_candidates[0].id)
        result = VotingFinalizationService.finalize_session(runoff.id)
        assert result is not None
        assert result.winner == runoff_candidates[0].user

    def test_runoff_tie_uses_deterministic_tie_break(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidates = list(VotingCandidate.objects.filter(session=session)[:2])
        voters = list(session.voters.all())
        for voter in voters[:3]:
            VoteSubmissionService.submit_vote(session, voter.user, candidates[0].id)
        for voter in voters[3:6]:
            VoteSubmissionService.submit_vote(session, voter.user, candidates[1].id)
        VotingFinalizationService.finalize_session(session.id)
        runoff = VotingSession.objects.get(round=round_obj, session_type=VotingSession.SessionType.RUNOFF)
        runoff_candidates = list(VotingCandidate.objects.filter(session=runoff))
        for voter in runoff.voters.all()[:3]:
            VoteSubmissionService.submit_vote(runoff, voter.user, runoff_candidates[0].id)
        for voter in runoff.voters.all()[3:6]:
            VoteSubmissionService.submit_vote(runoff, voter.user, runoff_candidates[1].id)
        result = VotingFinalizationService.finalize_session(runoff.id)
        assert result is not None
        assert result.is_tie is False
        assert result.tie_break_method == "DETERMINISTIC_CRYPTOGRAPHIC_TIE_BREAK"

    def test_tie_break_is_deterministic(self, api_client, ready_round_with_paid_contributions):
        from apps.susu.services.voting_service import TieBreakerService
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidates = list(VotingCandidate.objects.filter(session=session)[:2])
        tied = [candidates[0].id, candidates[1].id]
        digest1 = TieBreakerService.compute_canonical_input(session, tied, "abc")
        winner1, _ = TieBreakerService.deterministic_tie_break(session, tied, "abc")
        digest2 = TieBreakerService.compute_canonical_input(session, tied, "abc")
        winner2, _ = TieBreakerService.deterministic_tie_break(session, tied, "abc")
        assert winner1 == winner2
