import uuid

import pytest
from django.urls import reverse
from rest_framework import status

from apps.susu.models.voting import Vote, VotingCandidate, VotingSession, VotingVoter
from apps.susu.services.vote_service import VoteSubmissionService
from apps.susu.services.voting_service import VotingService
from apps.susu.services.voting_finalization import VotingFinalizationService
from apps.susu.tests.conftest import ready_round_with_paid_contributions


@pytest.mark.django_db
class TestBallots:
    def test_valid_vote_succeeds(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidate = VotingCandidate.objects.filter(session=session).exclude(user=verified_user).first()
        api_client.force_authenticate(user=verified_user)
        url = reverse("vote-submit", kwargs={"session_id": session.id})
        response = api_client.post(url, {"candidate_id": str(candidate.id)}, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert Vote.objects.filter(session=session, voter__user=verified_user).exists()

    def test_ballot_receipt_returned(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidate = VotingCandidate.objects.filter(session=session).exclude(user=verified_user).first()
        api_client.force_authenticate(user=verified_user)
        url = reverse("vote-submit", kwargs={"session_id": session.id})
        response = api_client.post(url, {"candidate_id": str(candidate.id)}, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert "receipt_reference" in response.data["data"]
        assert response.data["data"]["receipt_reference"].startswith("VOTE-")

    def test_second_vote_rejected(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidates = list(VotingCandidate.objects.filter(session=session).exclude(user=verified_user)[:2])
        VoteSubmissionService.submit_vote(session, verified_user, candidates[0].id)
        api_client.force_authenticate(user=verified_user)
        url = reverse("vote-submit", kwargs={"session_id": session.id})
        response = api_client.post(url, {"candidate_id": str(candidates[1].id)}, format="json")
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_vote_cannot_be_changed(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidates = list(VotingCandidate.objects.filter(session=session).exclude(user=verified_user)[:2])
        VoteSubmissionService.submit_vote(session, verified_user, candidates[0].id)
        api_client.force_authenticate(user=verified_user)
        url = reverse("vote-submit", kwargs={"session_id": session.id})
        response = api_client.post(url, {"candidate_id": str(candidates[1].id)}, format="json")
        assert response.status_code == status.HTTP_409_CONFLICT
        assert Vote.objects.filter(session=session, voter__user=verified_user, candidate=candidates[0]).exists()

    def test_vote_cannot_be_deleted_through_api(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidate = VotingCandidate.objects.filter(session=session).exclude(user=verified_user).first()
        vote = VoteSubmissionService.submit_vote(session, verified_user, candidate.id)
        api_client.force_authenticate(user=verified_user)
        url = reverse("my-vote", kwargs={"session_id": session.id})
        response = api_client.delete(url)
        assert response.status_code in (status.HTTP_405_METHOD_NOT_ALLOWED, status.HTTP_404_NOT_FOUND)
        assert Vote.objects.filter(id=vote.id).exists()

    def test_each_voter_gets_one_vote(self, api_client, ready_round_with_paid_contributions, verified_user, second_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidate = VotingCandidate.objects.filter(session=session).exclude(user=verified_user).first()
        VoteSubmissionService.submit_vote(session, verified_user, candidate.id)
        api_client.force_authenticate(user=second_user)
        url = reverse("vote-submit", kwargs={"session_id": session.id})
        response = api_client.post(url, {"candidate_id": str(candidate.id)}, format="json")
        assert response.status_code == status.HTTP_201_CREATED

    def test_idempotency_key_returns_original_result(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        candidate = VotingCandidate.objects.filter(session=session).exclude(user=verified_user).first()
        api_client.force_authenticate(user=verified_user)
        url = reverse("vote-submit", kwargs={"session_id": session.id})
        key = str(uuid.uuid4())
        response1 = api_client.post(url, {"candidate_id": str(candidate.id)}, format="json", HTTP_IDEMPOTENCY_KEY=key)
        assert response1.status_code == status.HTTP_201_CREATED
        response2 = api_client.post(url, {"candidate_id": str(candidate.id)}, format="json", HTTP_IDEMPOTENCY_KEY=key)
        assert response2.status_code == status.HTTP_201_CREATED
        assert response1.data["data"]["receipt_reference"] == response2.data["data"]["receipt_reference"]

    def test_different_session_allows_new_vote(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session1 = VotingService.ensure_primary_session(round_obj)
        candidate1 = VotingCandidate.objects.filter(session=session1).exclude(user=verified_user).first()
        VoteSubmissionService.submit_vote(session1, verified_user, candidate1.id)
        session1.status = VotingSession.Status.SUPERSEDED
        session1.save()
        session2 = VotingSession.objects.create(
            round=round_obj,
            session_number=2,
            session_type=VotingSession.SessionType.RUNOFF,
            parent_session=session1,
            status=VotingSession.Status.OPEN,
            eligible_voter_count=1,
            candidate_count=2,
            quorum_required=1,
        )
        VotingVoter.objects.create(session=session2, cycle_participant=session1.voters.first().cycle_participant, user=verified_user)
        candidate2 = VotingCandidate.objects.create(
            session=session2,
            cycle_participant=candidate1.cycle_participant,
            user=candidate1.user,
            display_name_snapshot="Test2",
        )
        api_client.force_authenticate(user=verified_user)
        url = reverse("vote-submit", kwargs={"session_id": session2.id})
        response = api_client.post(url, {"candidate_id": str(candidate2.id)}, format="json")
        assert response.status_code == status.HTTP_201_CREATED
