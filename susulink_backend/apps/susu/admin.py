from django.contrib import admin

from apps.susu.models.cycle import SusuCycle
from apps.susu.models.financial import (
    ContributionObligation,
    ContributionRound,
    PaymentTransaction,
)
from apps.susu.models.member import RoomMember
from apps.susu.models.participant import CycleParticipant
from apps.susu.models.payout import PayoutIntent, PayoutLedgerEntry, PayoutTransaction
from apps.susu.models.room import SusuRoom
from apps.susu.models.voting import (
    RecipientSelection,
    Vote,
    VotingCandidate,
    VotingCandidateResult,
    VotingResult,
    VotingSession,
    VotingVoter,
)


@admin.register(SusuRoom)
class SusuRoomAdmin(admin.ModelAdmin):
    list_display = ["name", "room_code", "owner", "status", "maximum_members", "contribution_amount", "created_at"]
    search_fields = ["name", "room_code", "owner__phone_number"]
    list_filter = ["status", "frequency", "created_at"]
    readonly_fields = ["room_code", "created_at", "updated_at"]


@admin.register(RoomMember)
class RoomMemberAdmin(admin.ModelAdmin):
    list_display = ["room", "user", "role", "status", "joined_at", "approved_at"]
    search_fields = ["room__name", "user__phone_number", "user__first_name", "user__last_name"]
    list_filter = ["status", "role", "created_at"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(SusuCycle)
class SusuCycleAdmin(admin.ModelAdmin):
    list_display = ["room", "cycle_number", "status", "started_at", "completed_at", "created_at"]
    search_fields = ["room__name", "cycle_number"]
    list_filter = ["status", "created_at"]
    readonly_fields = ["cycle_number", "contribution_amount_snapshot", "frequency_snapshot", "created_at", "updated_at"]


@admin.register(CycleParticipant)
class CycleParticipantAdmin(admin.ModelAdmin):
    list_display = ["cycle", "room_member", "user", "joined_cycle_at"]
    search_fields = ["cycle__room__name", "user__phone_number"]
    list_filter = ["joined_cycle_at"]
    readonly_fields = ["joined_cycle_at", "created_at", "updated_at"]


@admin.register(ContributionRound)
class ContributionRoundAdmin(admin.ModelAdmin):
    list_display = ["cycle", "round_number", "status", "total_pot", "starts_at", "completed_at", "created_at"]
    search_fields = ["cycle__room__name", "round_number"]
    list_filter = ["status", "created_at"]
    readonly_fields = ["round_number", "created_at", "updated_at"]


@admin.register(ContributionObligation)
class ContributionObligationAdmin(admin.ModelAdmin):
    list_display = ["round", "participant", "amount_due", "amount_paid", "status", "due_date", "paid_at"]
    search_fields = ["round__cycle__room__name", "participant__user__phone_number"]
    list_filter = ["status", "due_date", "paid_at"]
    readonly_fields = ["amount_due", "created_at", "updated_at"]


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ["round", "participant", "amount", "provider", "status", "transaction_reference", "processed_at"]
    search_fields = ["round__cycle__room__name", "participant__user__phone_number", "transaction_reference", "idempotency_key"]
    list_filter = ["status", "provider", "processed_at"]
    readonly_fields = ["idempotency_key", "created_at", "updated_at"]


@admin.register(VotingSession)
class VotingSessionAdmin(admin.ModelAdmin):
    list_display = ["round", "session_number", "session_type", "status", "closes_at", "finalized_at", "ballots_cast"]
    search_fields = ["round__cycle__room__name", "round__round_number"]
    list_filter = ["status", "session_type", "created_at"]
    readonly_fields = ["session_number", "result_digest", "created_at", "updated_at"]


@admin.register(VotingVoter)
class VotingVoterAdmin(admin.ModelAdmin):
    list_display = ["session", "cycle_participant", "user", "created_at"]
    search_fields = ["session__round__cycle__room__name", "user__phone_number"]
    list_filter = ["created_at"]


@admin.register(VotingCandidate)
class VotingCandidateAdmin(admin.ModelAdmin):
    list_display = ["session", "cycle_participant", "user", "display_name_snapshot", "verification_status_snapshot", "created_at"]
    search_fields = ["session__round__cycle__room__name", "display_name_snapshot", "user__phone_number"]
    list_filter = ["created_at"]


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ["session", "voter", "candidate", "submitted_at", "receipt_reference"]
    search_fields = ["session__round__cycle__room__name", "voter__user__phone_number", "receipt_reference"]
    list_filter = ["submitted_at"]
    readonly_fields = ["receipt_reference", "created_at", "updated_at"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(VotingResult)
class VotingResultAdmin(admin.ModelAdmin):
    list_display = ["session", "winner", "total_ballots", "quorum_met", "is_tie", "finalized_at"]
    search_fields = ["session__round__cycle__room__name", "winner__phone_number"]
    list_filter = ["quorum_met", "is_tie", "finalized_at"]
    readonly_fields = ["result_digest", "created_at", "updated_at"]


@admin.register(VotingCandidateResult)
class VotingCandidateResultAdmin(admin.ModelAdmin):
    list_display = ["result", "candidate", "vote_count", "rank"]
    search_fields = ["result__session__round__cycle__room__name", "candidate__display_name_snapshot"]
    list_filter = ["rank"]


@admin.register(RecipientSelection)
class RecipientSelectionAdmin(admin.ModelAdmin):
    list_display = ["round", "cycle", "user", "selection_method", "status", "selected_at", "payout_settled_at"]
    search_fields = ["round__cycle__room__name", "user__phone_number"]
    list_filter = ["status", "selection_method", "selected_at"]
    readonly_fields = ["selected_at", "payout_settled_at", "created_at", "updated_at"]


@admin.register(PayoutIntent)
class PayoutIntentAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "round",
        "recipient_name_snapshot",
        "amount",
        "currency",
        "provider_snapshot",
        "status",
        "block_reason",
        "failure_reason",
        "prepared_at",
        "created_at",
    ]
    search_fields = ["round__cycle__room__name", "recipient_name_snapshot", "idempotency_key", "provider_reference"]
    list_filter = ["status", "provider_snapshot", "created_at"]
    readonly_fields = [
        "idempotency_key",
        "prepared_at",
        "created_at",
        "updated_at",
        "recipient_name_snapshot",
        "account_name_snapshot",
        "account_number_snapshot",
        "provider_snapshot",
        "provider_reference",
        "failure_reason",
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PayoutTransaction)
class PayoutTransactionAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "payout_intent",
        "provider",
        "provider_reference",
        "amount",
        "currency",
        "status",
        "failure_code",
        "settled_at",
        "created_at",
    ]
    search_fields = ["payout_intent__id", "provider_reference", "provider"]
    list_filter = ["status", "provider", "settled_at"]
    readonly_fields = [
        "provider_reference",
        "created_at",
        "updated_at",
        "settled_at",
        "failure_code",
        "failure_reason",
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PayoutLedgerEntry)
class PayoutLedgerEntryAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "payout_transaction",
        "payout_intent",
        "round",
        "cycle",
        "entry_type",
        "direction",
        "amount",
        "currency",
        "posted_at",
    ]
    search_fields = ["payout_transaction__id", "payout_intent__id", "description"]
    list_filter = ["entry_type", "direction", "posted_at"]
    readonly_fields = [
        "payout_transaction",
        "payout_intent",
        "round",
        "cycle",
        "entry_type",
        "direction",
        "amount",
        "currency",
        "description",
        "posted_at",
        "created_at",
        "updated_at",
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
