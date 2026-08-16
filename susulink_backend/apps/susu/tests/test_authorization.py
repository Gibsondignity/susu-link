import uuid

import pytest
from django.urls import reverse
from rest_framework import status

from apps.accounts.models import IdentityVerification, User
from apps.susu.models.voting import VotingCandidate, VotingSession
from apps.susu.services.vote_service import VoteSubmissionService
from apps.susu.services.voting_service import VotingService
from apps.susu.services.voting_finalization import VotingFinalizationService
from apps.susu.tests.conftest import ready_round_with_paid_contributions
