import threading

import pytest
from django.db import connection, transaction
from django.utils import timezone

from apps.susu.models.financial import ContributionRound, PaymentTransaction
from apps.susu.models.payout import PayoutIntent
from apps.susu.models.voting import RecipientSelection
from apps.susu.services.payout_preparation import PayoutPreparationError, PayoutPreparationService


def _is_postgresql():
    return connection.vendor == "postgresql"


@pytest.mark.django_db
class TestPayoutPreparation:
    def test_finalized_winner_produces_payout_intent(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        payout_intent = PayoutPreparationService.prepare(selection.id)
        assert payout_intent is not None
        assert payout_intent.status == PayoutIntent.Status.READY
        assert payout_intent.amount == 1400
        assert payout_intent.currency == "GHS"
        assert payout_intent.provider_snapshot == "MTN_MOMO"
        assert payout_intent.recipient_name_snapshot == payout_intent.recipient.full_name
        assert payout_intent.account_name_snapshot == "Akosua Owusu"
        assert payout_intent.prepared_at is not None

    def test_wrong_round_state_rejected(self, ready_round_with_paid_contributions):
        round_obj = ready_round_with_paid_contributions
        round_obj.status = ContributionRound.Status.OPEN
        round_obj.save()
        from apps.susu.models.voting import VotingCandidate, VotingResult, VotingSession, VotingVoter
        session = VotingSession.objects.create(
            round=round_obj,
            session_number=1,
            session_type=VotingSession.SessionType.PRIMARY,
            status=VotingSession.Status.FINALIZED,
            eligible_voter_count=7,
            candidate_count=7,
            quorum_required=4,
            ballots_cast=7,
            finalized_at=timezone.now(),
        )
        for participant in round_obj.cycle.participants.all():
            VotingVoter.objects.create(session=session, cycle_participant=participant, user=participant.user)
            VotingCandidate.objects.create(
                session=session,
                cycle_participant=participant,
                user=participant.user,
                display_name_snapshot=participant.user.full_name or participant.user.phone_number,
            )
        participant = round_obj.cycle.participants.first()
        result = VotingResult.objects.create(
            session=session,
            winner=participant.user,
            total_ballots=7,
            eligible_voters=7,
            quorum_required=4,
            quorum_met=True,
            finalized_at=timezone.now(),
        )
        selection = RecipientSelection.objects.create(
            round=round_obj,
            cycle=round_obj.cycle,
            cycle_participant=participant,
            user=participant.user,
            voting_result=result,
        )
        with pytest.raises(PayoutPreparationError, match="not awaiting payout"):
            PayoutPreparationService.prepare(selection.id)

    def test_no_verified_payout_account_causes_blocked(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        selection.user.payout_accounts.all().delete()
        payout_intent = PayoutPreparationService.prepare(selection.id)
        assert payout_intent.status == PayoutIntent.Status.BLOCKED
        assert payout_intent.block_reason == "VERIFIED_PAYOUT_ACCOUNT_REQUIRED"
        assert payout_intent.amount == 0

    def test_unverified_payout_account_rejected(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        selection.user.payout_accounts.all().update(is_verified=False)
        payout_intent = PayoutPreparationService.prepare(selection.id)
        assert payout_intent.status == PayoutIntent.Status.BLOCKED
        assert payout_intent.block_reason == "VERIFIED_PAYOUT_ACCOUNT_REQUIRED"

    def test_recipient_cannot_be_replaced(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        payout_intent = PayoutPreparationService.prepare(selection.id)
        assert payout_intent.recipient_id == selection.user_id

    def test_amount_comes_from_backend_financial_records(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        expected = sum(
            pt.amount for pt in round_obj.payment_transactions.filter(status=PaymentTransaction.Status.SUCCESSFUL)
        )
        payout_intent = PayoutPreparationService.prepare(selection.id)
        assert payout_intent.amount == expected

    def test_payout_snapshot_created_correctly(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        payout_intent = PayoutPreparationService.prepare(selection.id)
        assert payout_intent.recipient_name_snapshot == selection.user.full_name or selection.user.phone_number
        assert payout_intent.account_name_snapshot == "Akosua Owusu"
        assert payout_intent.provider_snapshot == "MTN_MOMO"
        assert payout_intent.payout_account_id is not None

    def test_only_one_payout_intent_per_selection(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        intent1 = PayoutPreparationService.prepare(selection.id)
        intent2 = PayoutPreparationService.prepare(selection.id)
        assert intent1.id == intent2.id

    def test_payout_account_change_after_preparation_does_not_modify_snapshot(self, finalized_round_with_winner):
        from apps.accounts.models import PayoutAccount
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        payout_intent = PayoutPreparationService.prepare(selection.id)
        original_snapshot = payout_intent.account_number_snapshot
        original_name = payout_intent.account_name_snapshot

        existing_primary = PayoutAccount.objects.filter(user=selection.user, is_primary=True).first()
        if existing_primary:
            existing_primary.is_primary = False
            existing_primary.save()

        new_account = PayoutAccount.objects.create(
            user=selection.user,
            provider="MTN_MOMO",
            account_number="0249998888",
            account_name="New Account",
            is_verified=True,
            is_primary=True,
        )
        payout_intent.refresh_from_db()
        assert payout_intent.account_number_snapshot == original_snapshot
        assert payout_intent.account_name_snapshot == original_name
        assert payout_intent.payout_account_id != new_account.id

    @pytest.mark.skipif(not _is_postgresql(), reason="Concurrency tests require PostgreSQL")
    def test_concurrent_preparation_does_not_duplicate_intent(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        results = []
        exceptions = []

        def prepare():
            try:
                with transaction.atomic():
                    intent = PayoutPreparationService.prepare(selection.id)
                    results.append(intent.id)
            except Exception as exc:  # noqa: BLE001
                exceptions.append(str(exc))

        threads = [threading.Thread(target=prepare) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(exceptions) == 0
        assert len(set(results)) == 1

    def test_reconciliation_failure_blocks_payout(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        for pt in round_obj.payment_transactions.filter(status=PaymentTransaction.Status.SUCCESSFUL):
            pt.status = PaymentTransaction.Status.FAILED
            pt.save()
        payout_intent = PayoutPreparationService.prepare(selection.id)
        assert payout_intent.status == PayoutIntent.Status.BLOCKED
        assert payout_intent.block_reason == "FINANCIAL_RECONCILIATION_REQUIRED"

    def test_payout_preparation_does_not_change_ledger(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        paid_before = round_obj.obligations.filter(status="PAID").count()
        PayoutPreparationService.prepare(selection.id)
        paid_after = round_obj.obligations.filter(status="PAID").count()
        assert paid_before == paid_after

    def test_payout_preparation_does_not_mark_recipient_paid(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        PayoutPreparationService.prepare(selection.id)
        selection.refresh_from_db()
        assert selection.status == RecipientSelection.Status.SELECTED

    def test_payout_preparation_does_not_open_next_round(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        PayoutPreparationService.prepare(selection.id)
        round_obj.refresh_from_db()
        assert round_obj.status == ContributionRound.Status.AWAITING_PAYOUT
