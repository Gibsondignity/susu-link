import threading
import time

import pytest
from django.db import transaction, connection
from django.urls import reverse
from rest_framework import status

from apps.susu.models.voting import Vote, VotingCandidate, VotingSession
from apps.susu.services.vote_service import VoteSubmissionService
from apps.susu.services.voting_service import VotingService
from apps.susu.services.voting_finalization import VotingFinalizationService
from apps.susu.tests.conftest import ready_round_with_paid_contributions


def _is_postgresql():
    return connection.vendor == "postgresql"


@pytest.mark.django_db
class TestConcurrency:
    @pytest.mark.skipif(not _is_postgresql(), reason="Concurrency tests require PostgreSQL")
    def test_concurrent_votes_from_same_voter(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidate = VotingCandidate.objects.filter(session=session).exclude(user=verified_user).first()
        voter = session.voters.get(user=verified_user)
        errors = []
        results = []

        def cast_vote():
            try:
                with transaction.atomic():
                    vote = VoteSubmissionService.submit_vote(session, verified_user, candidate.id)
                    results.append(vote.id)
            except Exception as exc:
                errors.append(str(exc))

        threads = [threading.Thread(target=cast_vote) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 4
        assert len(set(results)) == 1
        assert Vote.objects.filter(session=session, voter=voter).count() == 1

    @pytest.mark.skipif(not _is_postgresql(), reason="Concurrency tests require PostgreSQL")
    def test_concurrent_finalization(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidates = list(VotingCandidate.objects.filter(session=session))
        for voter in session.voters.all():
            VoteSubmissionService.submit_vote(session, voter.user, candidates[0].id)

        errors = []
        results = []

        def finalize():
            try:
                with transaction.atomic():
                    result = VotingFinalizationService.finalize_session(session.id)
                    if result:
                        results.append(result.id)
            except Exception as exc:
                errors.append(str(exc))

        threads = [threading.Thread(target=finalize) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 4
        assert len(set(results)) == 1
        session.refresh_from_db()
        assert session.status == VotingSession.Status.FINALIZED

    def test_final_ballot_race(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidates = list(VotingCandidate.objects.filter(session=session))
        voters = list(session.voters.all())
        for voter in voters[:-2]:
            VoteSubmissionService.submit_vote(session, voter.user, candidates[0].id)

        results = []
        errors = []

        def cast_final_ballot(voter_user, candidate_id):
            try:
                with transaction.atomic():
                    vote = VoteSubmissionService.submit_vote(session, voter_user, candidate_id)
                    results.append(vote.id)
            except Exception as exc:
                errors.append(str(exc))

        threads = [
            threading.Thread(target=cast_final_ballot, args=(voters[-2].user, candidates[0].id)),
            threading.Thread(target=cast_final_ballot, args=(voters[-1].user, candidates[0].id)),
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        assert len(results) == 2
        assert Vote.objects.filter(session=session).count() == session.eligible_voter_count
