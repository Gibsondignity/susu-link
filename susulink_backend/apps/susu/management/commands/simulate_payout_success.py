import logging

from django.core.management.base import BaseCommand
from django.db.models import Sum

from apps.susu.models.payout import PayoutIntent, PayoutLedgerEntry, PayoutTransaction
from apps.susu.services.payout_execution import PayoutExecutionService
from apps.susu.services.payout_settlement import PayoutSettlementService

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Simulate successful payout settlement for a READY PayoutIntent (development only)."

    def add_arguments(self, parser):
        parser.add_argument("intent_id", type=str, help="PayoutIntent UUID")

    def handle(self, *args, **options):
        intent_id = options["intent_id"]
        try:
            payout_intent = PayoutIntent.objects.get(id=intent_id)
        except PayoutIntent.DoesNotExist:
            self.stderr.write(f"PayoutIntent {intent_id} not found.")
            raise SystemExit(1)

        if payout_intent.status != PayoutIntent.Status.READY:
            self.stderr.write(f"PayoutIntent is not READY. Current status: {payout_intent.status}")
            raise SystemExit(1)

        from apps.susu.providers import MockPayoutProvider

        provider = MockPayoutProvider()
        response = provider.initiate_payout(payout_intent)
        self.stdout.write(f"Provider response: {response}")

        payout_intent, settlement = PayoutExecutionService.execute(payout_intent.id)
        self.stdout.write(f"Execution started. Status: {payout_intent.status}")

        success_response = provider.simulate_success(payout_intent)
        self.stdout.write(f"Simulated success: {success_response}")

        settlement = PayoutSettlementService.process_success(
            payout_intent_id=payout_intent.id,
            provider_reference=success_response["provider_reference"],
            amount=success_response["amount"],
            currency=success_response["currency"],
            metadata=success_response,
        )
        self.stdout.write(f"Settlement completed. Transaction: {settlement.id} Status: {settlement.status}")
        self.stdout.write("Payout simulation complete.")
