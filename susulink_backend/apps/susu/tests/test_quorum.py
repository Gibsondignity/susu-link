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
class TestQuorum:
    def test_2_eligible_quorum_2(self, api_client, ready_round_with_paid_contributions, second_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        assert session.quorum_required == 4  # 7 eligible voters

    def test_quorum_reached_selects_winner(self, api_client, ready_round_with_paid_contributions, verified_user, second_user, third_user, fourth_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidates = list(VotingCandidate.objects.filter(session=session))
        for participant in session.voters.all()[:4]:
            VoteSubmissionService.submit_vote(session, participant.user, candidates[0].id)
        result = VotingFinalizationService.finalize_session(session.id)
        assert result is not None
        assert result.quorum_met is True

    def test_quorum_not_reached_no_recipient(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidates = list(VotingCandidate.objects.filter(session=session))
        for participant in session.voters.all()[:3]:
            VoteSubmissionService.submit_vote(session, participant.user, candidates[0].id)
        result = VotingFinalizationService.finalize_session(session.id)
        assert result is None
        session.refresh_from_db()
        assert session.status == VotingSession.Status.NO_QUORUM

    def test_no_recipient_selection_without_quorum(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidates = list(VotingCandidate.objects.filter(session=session))
        for participant in session.voters.all()[:3]:
            VoteSubmissionService.submit_vote(session, participant.user, candidates[0].id)
        VotingFinalizationService.finalize_session(session.id)
        from apps.susu.models.voting import RecipientSelection
        assert not RecipientSelection.objects.filter(round=round_obj, status=RecipientSelection.Status.SELECTED).exists()
