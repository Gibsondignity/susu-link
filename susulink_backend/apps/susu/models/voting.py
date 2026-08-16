import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.core.models import TimeStampedModel


class VotingSession(TimeStampedModel):
    class SessionType(models.TextChoices):
        PRIMARY = "PRIMARY", "Primary"
        RUNOFF = "RUNOFF", "Runoff"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        OPEN = "OPEN", "Open"
        FINALIZING = "FINALIZING", "Finalizing"
        FINALIZED = "FINALIZED", "Finalized"
        NO_QUORUM = "NO_QUORUM", "No Quorum"
        SUPERSEDED = "SUPERSEDED", "Superseded"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    round = models.ForeignKey("susu.ContributionRound", on_delete=models.PROTECT, related_name="voting_sessions")
    session_number = models.PositiveIntegerField()
    session_type = models.CharField(max_length=10, choices=SessionType.choices, default=SessionType.PRIMARY)
    parent_session = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="runoff_sessions")
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    opened_at = models.DateTimeField(null=True, blank=True)
    closes_at = models.DateTimeField(null=True, blank=True)
    finalized_at = models.DateTimeField(null=True, blank=True)
    eligible_voter_count = models.PositiveIntegerField(default=0)
    candidate_count = models.PositiveIntegerField(default=0)
    quorum_required = models.PositiveIntegerField(default=0)
    ballots_cast = models.PositiveIntegerField(default=0)
    result_digest = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "voting_sessions"
        indexes = [
            models.Index(fields=["round", "session_number"]),
            models.Index(fields=["round", "status"]),
            models.Index(fields=["status", "closes_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["round", "session_number"],
                name="voting_sessions_unique_round_session_number",
            ),
            models.UniqueConstraint(
                fields=["round"],
                condition=Q(status="OPEN"),
                name="voting_sessions_one_open_per_round",
            ),
            models.CheckConstraint(
                condition=Q(session_number__gte=1),
                name="voting_sessions_session_number_positive",
            ),
        ]

    def __str__(self):
        return f"Round {self.round_id} - Session {self.session_number} ({self.status})"


class VotingVoter(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey("susu.VotingSession", on_delete=models.CASCADE, related_name="voters")
    cycle_participant = models.ForeignKey("susu.CycleParticipant", on_delete=models.PROTECT, related_name="voting_voters")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="voting_voters")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "voting_voters"
        indexes = [
            models.Index(fields=["session", "cycle_participant"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "cycle_participant"],
                name="voting_voters_unique_session_participant",
            ),
        ]

    def __str__(self):
        return f"Session {self.session_id} - {self.user_id}"


class VotingCandidate(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey("susu.VotingSession", on_delete=models.CASCADE, related_name="candidates")
    cycle_participant = models.ForeignKey("susu.CycleParticipant", on_delete=models.PROTECT, related_name="voting_candidates")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="voting_candidates")
    display_name_snapshot = models.CharField(max_length=255)
    verification_status_snapshot = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "voting_candidates"
        indexes = [
            models.Index(fields=["session", "cycle_participant"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "cycle_participant"],
                name="voting_candidates_unique_session_participant",
            ),
        ]

    def __str__(self):
        return f"Session {self.session_id} - {self.display_name_snapshot}"


class Vote(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey("susu.VotingSession", on_delete=models.PROTECT, related_name="votes")
    voter = models.ForeignKey("susu.VotingVoter", on_delete=models.PROTECT, related_name="votes")
    candidate = models.ForeignKey("susu.VotingCandidate", on_delete=models.PROTECT, related_name="votes")
    submitted_at = models.DateTimeField(default=timezone.now)
    receipt_reference = models.CharField(max_length=20, unique=True, db_index=True)
    idempotency_key = models.CharField(max_length=255, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "votes"
        indexes = [
            models.Index(fields=["session", "voter"]),
            models.Index(fields=["session", "candidate"]),
            models.Index(fields=["session", "idempotency_key"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "voter"],
                name="votes_unique_session_voter",
            ),
        ]

    def __str__(self):
        return f"Session {self.session_id} - {self.voter_id} → {self.candidate_id}"


class VotingResult(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.OneToOneField("susu.VotingSession", on_delete=models.PROTECT, related_name="result")
    winner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="voting_wins")
    total_ballots = models.PositiveIntegerField(default=0)
    eligible_voters = models.PositiveIntegerField(default=0)
    quorum_required = models.PositiveIntegerField(default=0)
    quorum_met = models.BooleanField(default=False)
    is_tie = models.BooleanField(default=False)
    tie_break_method = models.CharField(max_length=50, blank=True)
    tie_break_input_digest = models.CharField(max_length=64, blank=True)
    result_digest = models.CharField(max_length=64, blank=True)
    finalized_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "voting_results"
        indexes = [
            models.Index(fields=["session"]),
            models.Index(fields=["finalized_at"]),
        ]

    def __str__(self):
        return f"Result for Session {self.session_id}"


class VotingCandidateResult(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    result = models.ForeignKey("susu.VotingResult", on_delete=models.CASCADE, related_name="candidate_results")
    candidate = models.ForeignKey("susu.VotingCandidate", on_delete=models.PROTECT, related_name="results")
    vote_count = models.PositiveIntegerField(default=0)
    rank = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "voting_candidate_results"
        indexes = [
            models.Index(fields=["result", "rank"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["result", "candidate"],
                name="voting_candidate_results_unique_result_candidate",
            ),
        ]

    def __str__(self):
        return f"Result {self.result_id} - {self.candidate.display_name_snapshot}: {self.vote_count}"


class RecipientSelection(TimeStampedModel):
    class Status(models.TextChoices):
        SELECTED = "SELECTED", "Selected"
        VOIDED = "VOIDED", "Voided"

    class SelectionMethod(models.TextChoices):
        VOTE = "VOTE", "Vote"
        RUNOFF = "RUNOFF", "Runoff"
        TIE_BREAK = "TIE_BREAK", "Tie Break"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    round = models.ForeignKey("susu.ContributionRound", on_delete=models.PROTECT, related_name="recipient_selections")
    cycle = models.ForeignKey("susu.SusuCycle", on_delete=models.PROTECT, related_name="recipient_selections")
    cycle_participant = models.ForeignKey("susu.CycleParticipant", on_delete=models.PROTECT, related_name="recipient_selections")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="recipient_selections")
    voting_result = models.ForeignKey("susu.VotingResult", on_delete=models.PROTECT, related_name="recipient_selections")
    selection_method = models.CharField(max_length=15, choices=SelectionMethod.choices, default=SelectionMethod.VOTE)
    selected_at = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SELECTED)
    payout_settled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "recipient_selections"
        indexes = [
            models.Index(fields=["round", "status"]),
            models.Index(fields=["cycle", "status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["round"],
                condition=Q(status="SELECTED"),
                name="recipient_selections_one_active_per_round",
            ),
        ]

    def __str__(self):
        return f"Round {self.round_id} - {self.user_id} ({self.status})"


def generate_vote_receipt() -> str:
    raw = f"{uuid.uuid4().hex[:12].upper()}"
    return f"VOTE-{raw[:8]}"
