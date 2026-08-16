from rest_framework import serializers

from apps.susu.models.voting import (
    RecipientSelection,
    Vote,
    VotingCandidate,
    VotingCandidateResult,
    VotingResult,
    VotingSession,
)


class VotingCandidateSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(read_only=True)

    class Meta:
        model = VotingCandidate
        fields = ["id", "display_name_snapshot", "verification_status_snapshot"]
        read_only_fields = fields


class VotingSessionSerializer(serializers.ModelSerializer):
    candidates = serializers.SerializerMethodField()
    has_voted = serializers.SerializerMethodField()
    ballot_receipt = serializers.SerializerMethodField()

    class Meta:
        model = VotingSession
        fields = [
            "id",
            "session_number",
            "session_type",
            "status",
            "opened_at",
            "closes_at",
            "finalized_at",
            "eligible_voter_count",
            "candidate_count",
            "quorum_required",
            "ballots_cast",
            "candidates",
            "has_voted",
            "ballot_receipt",
        ]
        read_only_fields = fields

    def get_candidates(self, obj):
        candidates = VotingCandidate.objects.filter(session=obj).select_related("user")
        return VotingCandidateSerializer(candidates, many=True).data

    def get_has_voted(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return Vote.objects.filter(session=obj, voter__user=request.user).exists()

    def get_ballot_receipt(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        ballot = Vote.objects.filter(session=obj, voter__user=request.user).first()
        return ballot.receipt_reference if ballot else None


class VotingResultSerializer(serializers.ModelSerializer):
    winner = serializers.SerializerMethodField()
    results = serializers.SerializerMethodField()

    class Meta:
        model = VotingResult
        fields = [
            "id",
            "status",
            "eligible_voters",
            "ballots_cast",
            "quorum_required",
            "quorum_met",
            "winner",
            "results",
            "is_tie",
            "tie_break_method",
            "result_digest",
            "finalized_at",
        ]
        read_only_fields = fields

    def get_winner(self, obj):
        if not obj.winner:
            return None
        return {
            "id": str(obj.winner.id),
            "name": obj.winner.full_name or obj.winner.phone_number,
        }

    def get_results(self, obj):
        candidate_results = VotingCandidateResult.objects.filter(result=obj).select_related("candidate").order_by("rank")
        return [
            {
                "candidate": cr.candidate.display_name_snapshot,
                "votes": cr.vote_count,
            }
            for cr in candidate_results
        ]


class VotingSessionResultSerializer(serializers.Serializer):
    status = serializers.CharField()
    finalized = serializers.BooleanField()
    closes_at = serializers.DateTimeField(allow_null=True)
    eligible_voters = serializers.IntegerField()
    ballots_cast = serializers.IntegerField()
    quorum_required = serializers.IntegerField()
    quorum_met = serializers.BooleanField()
    winner = serializers.DictField(allow_null=True)
    results = serializers.ListField(allow_empty=True)
    is_tie = serializers.BooleanField()
    tie_break_method = serializers.CharField(allow_blank=True)
    result_digest = serializers.CharField(allow_blank=True)
    finalized_at = serializers.DateTimeField(allow_null=True)


class RecipientSelectionSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()

    class Meta:
        model = RecipientSelection
        fields = [
            "id",
            "round",
            "cycle",
            "user",
            "selection_method",
            "selected_at",
            "status",
        ]
        read_only_fields = fields

    def get_user(self, obj):
        return {
            "id": str(obj.user.id),
            "name": obj.user.full_name or obj.user.phone_number,
        }


class VoteSubmitSerializer(serializers.Serializer):
    candidate_id = serializers.UUIDField()

    def validate_candidate_id(self, value):
        request = self.context.get("request")
        session = self.context.get("session")
        if not session or not request:
            raise serializers.ValidationError("Invalid request context.")
        if not VotingCandidate.objects.filter(id=value, session=session).exists():
            raise serializers.ValidationError("Invalid candidate for this voting session.")
        return value


class MyVoteSerializer(serializers.ModelSerializer):
    candidate = serializers.SerializerMethodField()

    class Meta:
        model = Vote
        fields = ["id", "receipt_reference", "submitted_at", "candidate"]
        read_only_fields = fields

    def get_candidate(self, obj):
        return {
            "id": str(obj.candidate.id),
            "name": obj.candidate.display_name_snapshot,
        }
