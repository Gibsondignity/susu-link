import threading

import pytest
from django.db import connection, transaction
from django.db.models import Sum

from apps.susu.models.financial import ContributionRound
from apps.susu.models.payout import PayoutIntent, PayoutLedgerEntry, PayoutTransaction
from apps.susu.models.voting import RecipientSelection
from apps.susu.services.payout_execution import PayoutExecutionError, PayoutExecutionService
from apps.susu.services.payout_settlement import PayoutSettlementError, PayoutSettlementService


def _is_postgresql():
    return connection.vendor == "postgresql"


@pytest.mark.django_db
class TestPayoutExecution:
    def test_ready_payout_can_be_executed(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        assert payout_intent.status == PayoutIntent.Status.READY

        executed_intent, settlement = PayoutExecutionService.execute(payout_intent.id)
        assert executed_intent.status == PayoutIntent.Status.PROCESSING
        assert executed_intent.provider_reference.startswith("MOCK-PAYOUT")
        assert settlement is not None
        assert settlement.status == PayoutTransaction.Status.PROCESSING

    def test_wrong_status_rejected(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        payout_intent.status = PayoutIntent.Status.BLOCKED
        payout_intent.save(update_fields=["status"])

        with pytest.raises(PayoutExecutionError, match="not ready for execution"):
            PayoutExecutionService.execute(payout_intent.id)

    def test_execution_marks_processing(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)
        payout_intent.refresh_from_db()
        assert payout_intent.status == PayoutIntent.Status.PROCESSING
        assert payout_intent.provider_reference != ""

    def test_duplicate_execution_returns_existing(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        executed_intent, settlement = PayoutExecutionService.execute(payout_intent.id)
        assert executed_intent.status == PayoutIntent.Status.PROCESSING
        assert settlement is not None

        executed_intent2, settlement2 = PayoutExecutionService.execute(payout_intent.id)
        assert executed_intent2.status == PayoutIntent.Status.PROCESSING
        assert settlement2.id == settlement.id


@pytest.mark.django_db
class TestPayoutSettlement:
    def test_successful_settlement_creates_transaction(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )
        assert settlement.status == PayoutTransaction.Status.SUCCEEDED
        assert settlement.settled_at is not None

    def test_successful_settlement_marks_payout_succeeded(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )
        payout_intent.refresh_from_db()
        assert payout_intent.status == PayoutIntent.Status.SUCCEEDED

    def test_successful_settlement_creates_ledger_entries(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )

        entries = PayoutLedgerEntry.objects.filter(payout_transaction=settlement)
        assert entries.count() == 2
        directions = set(entries.values_list("direction", flat=True))
        assert directions == {PayoutLedgerEntry.Direction.DEBIT, PayoutLedgerEntry.Direction.CREDIT}
        total = entries.aggregate(total=Sum("amount"))["total"] or 0
        assert total == payout_intent.amount * 2

    def test_successful_settlement_marks_recipient_paid(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )
        selection.refresh_from_db()
        assert selection.payout_settled_at is not None

    def test_successful_settlement_does_not_open_next_round(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )
        round_obj.refresh_from_db()
        assert round_obj.status == ContributionRound.Status.AWAITING_PAYOUT

    def test_failed_payout_does_not_alter_ledger(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        failure_response = provider.simulate_failure(payout_intent, failure_code="MOCK_ERROR", failure_reason="Test failure")
        settlement = PayoutSettlementService.process_failure(
            payout_intent_id=payout_intent.id,
            provider_reference=failure_response["provider_reference"],
            failure_code=failure_response["failure_code"],
            failure_reason=failure_response["failure_reason"],
        )
        assert settlement.status == PayoutTransaction.Status.FAILED
        assert PayoutLedgerEntry.objects.filter(payout_transaction=settlement).count() == 0

    def test_failed_payout_recipient_remains_unpaid(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        failure_response = provider.simulate_failure(payout_intent)
        PayoutSettlementService.process_failure(
            payout_intent_id=payout_intent.id,
            provider_reference=failure_response["provider_reference"],
            failure_code=failure_response["failure_code"],
            failure_reason=failure_response["failure_reason"],
        )
        selection.refresh_from_db()
        assert selection.payout_settled_at is None

    def test_duplicate_success_creates_one_settlement(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        settlement1 = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )
        settlement2 = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
        )
        assert settlement1.id == settlement2.id
        assert PayoutTransaction.objects.filter(payout_intent=payout_intent, status=PayoutTransaction.Status.SUCCEEDED).count() == 1

    def test_wrong_amount_goes_to_review(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)
        payout_intent.refresh_from_db()

        with pytest.raises(PayoutSettlementError, match="Amount mismatch"):
            PayoutSettlementService.process_success(
                payout_intent_id=payout_intent.id,
                provider_reference=payout_intent.provider_reference,
                amount="999.99",
                currency=payout_intent.currency,
            )

    def test_wrong_currency_goes_to_review(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)
        payout_intent.refresh_from_db()

        with pytest.raises(PayoutSettlementError, match="Currency mismatch"):
            PayoutSettlementService.process_success(
                payout_intent_id=payout_intent.id,
                provider_reference=payout_intent.provider_reference,
                amount=str(payout_intent.amount),
                currency="USD",
            )

    @pytest.mark.skipif(not _is_postgresql(), reason="Concurrency tests require PostgreSQL")
    def test_concurrent_success_only_one_settlement(self, finalized_round_with_winner):
        round_obj = finalized_round_with_winner
        selection = round_obj.recipient_selections.filter(status=RecipientSelection.Status.SELECTED).first()
        from apps.susu.providers import MockPayoutProvider
        from apps.susu.services.payout_preparation import PayoutPreparationService

        payout_intent = PayoutPreparationService.prepare(selection.id)
        PayoutExecutionService.execute(payout_intent.id)

        provider = MockPayoutProvider()
        success_response = provider.simulate_success(payout_intent)
        results = []
        exceptions = []

        def settle():
            try:
                with transaction.atomic():
                    settlement = PayoutSettlementService.process_success(
                        payout_intent_id=payout_intent.id,
                        provider_reference=success_response["provider_reference"],
                        amount=success_response["amount"],
                        currency=success_response["currency"],
                    )
                    results.append(settlement.id)
            except Exception as exc:  # noqa: BLE001
                exceptions.append(str(exc))

        threads = [threading.Thread(target=settle) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(exceptions) == 0
        assert len(set(results)) == 1
        assert PayoutTransaction.objects.filter(payout_intent=payout_intent, status=PayoutTransaction.Status.SUCCEEDED).count() == 1
        assert PayoutLedgerEntry.objects.filter(payout_intent=payout_intent).count() == 2
