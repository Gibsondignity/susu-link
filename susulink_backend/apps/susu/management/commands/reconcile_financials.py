import logging

from django.core.management.base import BaseCommand
from django.db.models import Sum

from apps.susu.models.financial import (
    ContributionObligation,
    ContributionRound,
    PaymentTransaction,
)
from apps.susu.models.payout import PayoutIntent, PayoutLedgerEntry, PayoutTransaction

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Reconcile round finances: verify expected totals match settled amounts and payouts."

    def add_arguments(self, parser):
        parser.add_argument("--round", type=str, help="ContributionRound UUID to reconcile")
        parser.add_argument("--cycle", type=str, help="SusuCycle UUID to reconcile")

    def handle(self, *args, **options):
        rounds = ContributionRound.objects.all()
        if options["round"]:
            rounds = rounds.filter(id=options["round"])
        elif options["cycle"]:
            rounds = rounds.filter(cycle_id=options["cycle"])

        checked = 0
        issues = 0
        for round_obj in rounds:
            checked += 1
            obligations_total = (
                ContributionObligation.objects.filter(round=round_obj)
                .aggregate(total=Sum("amount_due"))["total"]
                or 0
            )
            settled_total = (
                PaymentTransaction.objects.filter(round=round_obj, status=PaymentTransaction.Status.SUCCESSFUL)
                .aggregate(total=Sum("amount"))["total"]
                or 0
            )
            round_total_pot = round_obj.total_pot or 0
            if obligations_total != settled_total:
                self.stdout.write(
                    self.style.WARNING(
                        f"Round {round_obj.id}: obligations {obligations_total} != settled {settled_total}"
                    )
                )
                issues += 1
            if settled_total != round_total_pot:
                self.stdout.write(
                    self.style.WARNING(
                        f"Round {round_obj.id}: settled {settled_total} != total_pot {round_total_pot}"
                    )
                )
                issues += 1

            payout_intents = PayoutIntent.objects.filter(round=round_obj, status=PayoutIntent.Status.SUCCEEDED)
            for intent in payout_intents:
                ledger_total = (
                    PayoutLedgerEntry.objects.filter(payout_intent=intent)
                    .aggregate(total=Sum("amount"))["total"]
                    or 0
                )
                if ledger_total != intent.amount:
                    self.stdout.write(
                        self.style.WARNING(
                            f"PayoutIntent {intent.id}: ledger total {ledger_total} != intent amount {intent.amount}"
                        )
                    )
                    issues += 1

                settlements = PayoutTransaction.objects.filter(payout_intent=intent, status=PayoutTransaction.Status.SUCCEEDED)
                if settlements.count() != 1:
                    self.stdout.write(
                        self.style.WARNING(
                            f"PayoutIntent {intent.id}: expected 1 successful settlement, found {settlements.count()}"
                        )
                    )
                    issues += 1

        self.stdout.write(f"Rounds checked: {checked}")
        self.stdout.write(f"Issues found: {issues}")
        if issues:
            raise SystemExit(1)
        self.stdout.write("Financial reconciliation passed.")
