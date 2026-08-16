import uuid

import pytest
from django.urls import reverse
from rest_framework import status

from apps.susu.models.financial import ContributionRound
from apps.susu.models.voting import VotingSession
from apps.susu.services.voting_service import VotingService
from apps.susu.tests.conftest import active_cycle_with_round


@pytest.mark.django_db
class TestVotingSessionCreation:
    def test_ready_round_creates_primary_session(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        assert session is not None
        assert session.session_number == 1
        assert session.session_type == VotingSession.SessionType.PRIMARY
        assert session.status == VotingSession.Status.OPEN
        assert session.eligible_voter_count == 7
        assert session.candidate_count == 7

    def test_open_round_does_not_create_session(self, api_client, active_cycle_with_round):
        cycle = active_cycle_with_round
        round_obj = ContributionRound.objects.create(
            cycle=cycle,
            round_number=1,
            status=ContributionRound.Status.OPEN,
            platform_fee_snapshot=0,
            platform_fee_rate_snapshot=0,
            total_pot=1400,
        )
        session = VotingService.ensure_primary_session(round_obj)
        assert session is None

    def test_wrong_round_state_rejected(self, api_client, active_cycle_with_round):
        cycle = active_cycle_with_round
        round_obj = ContributionRound.objects.create(
            cycle=cycle,
            round_number=1,
            status=ContributionRound.Status.PENDING,
            platform_fee_snapshot=0,
            platform_fee_rate_snapshot=0,
            total_pot=1400,
        )
        session = VotingService.ensure_primary_session(round_obj)
        assert session is None

    def test_exactly_one_primary_session_created(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        session1 = VotingService.ensure_primary_session(round_obj)
        assert session1 is not None, "Session1 should not be None"
        round_obj.refresh_from_db()
        session2 = VotingService.ensure_primary_session(round_obj)
        assert session2 is not None, "Session2 should not be None"
        assert session1.id == session2.id

    def test_quorum_correctly_calculated(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        assert session.quorum_required == 4

    def test_deadline_assigned_server_side(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        assert session.closes_at is not None
        assert session.opened_at is not None

    def test_concurrent_calls_do_not_create_duplicates(self, api_client, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        import threading
        results = []
        exceptions = []

        def create_session():
            try:
                with transaction.atomic():
                    session = VotingService.ensure_primary_session(round_obj)
                    if session:
                        results.append(session.id)
            except Exception as exc:
                exceptions.append(str(exc))

        threads = [threading.Thread(target=create_session) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        non_empty = [r for r in results if r is not None]
        assert len(non_empty) > 0
        assert len(set(non_empty)) == 1
