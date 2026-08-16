import uuid

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from unittest import mock

from apps.susu.models.voting import Vote, VotingCandidate, VotingSession
from apps.susu.services.vote_service import VoteSubmissionService
from apps.susu.services.voting_service import VotingService
from apps.susu.tests.conftest import ready_round_with_paid_contributions


@pytest.mark.django_db
class TestDeadlines:
    def test_vote_before_opens_rejected(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        session.status = VotingSession.Status.PENDING
        session.opened_at = timezone.now() + timezone.timedelta(hours=1)
        session.closes_at = timezone.now() + timezone.timedelta(hours=2)
        session.save()
        candidate = VotingCandidate.objects.filter(session=session).exclude(user=verified_user).first()
        api_client.force_authenticate(user=verified_user)
        url = reverse("vote-submit", kwargs={"session_id": session.id})
        response = api_client.post(url, {"candidate_id": str(candidate.id)}, format="json")
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_vote_after_closes_rejected(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        session.closes_at = timezone.now() - timezone.timedelta(minutes=1)
        session.save()
        candidate = VotingCandidate.objects.filter(session=session).exclude(user=verified_user).first()
        api_client.force_authenticate(user=verified_user)
        url = reverse("vote-submit", kwargs={"session_id": session.id})
        response = api_client.post(url, {"candidate_id": str(candidate.id)}, format="json")
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_vote_during_valid_window_succeeds(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        session.closes_at = timezone.now() + timezone.timedelta(hours=1)
        session.save()
        candidate = VotingCandidate.objects.filter(session=session).exclude(user=verified_user).first()
        api_client.force_authenticate(user=verified_user)
        url = reverse("vote-submit", kwargs={"session_id": session.id})
        response = api_client.post(url, {"candidate_id": str(candidate.id)}, format="json")
        assert response.status_code == status.HTTP_201_CREATED

    def test_deadline_cannot_be_modified_by_client(self, api_client, ready_round_with_paid_contributions, verified_user):
        round_obj = ready_round_with_paid_contributions
        session = VotingService.ensure_primary_session(round_obj)
        original_closes = session.closes_at
        api_client.force_authenticate(user=verified_user)
        url = reverse("round-voting", kwargs={"round_id": round_obj.id})
        response = api_client.patch(url, {"closes_at": timezone.now().isoformat()}, format="json")
        assert response.status_code in (status.HTTP_405_METHOD_NOT_ALLOWED, status.HTTP_404_NOT_FOUND)
        session.refresh_from_db()
        assert session.closes_at == original_closes
