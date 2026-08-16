import logging

from django.core.management.base import BaseCommand
from django.db.models import Sum

from apps.susu.models.financial import (
    ContributionObligation,
    ContributionRound,
    PaymentTransaction,
)

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Verify ledger integrity: obligations vs successful payments per round."

    def add_arguments(self, parser):
        parser.add_argument("--round", type=str, help="ContributionRound UUID to verify")
        parser.add_argument("--cycle", type=str, help="SusuCycle UUID to verify")

    def handle(self, *args, **options):
        rounds = ContributionRound.objects.all()
        if options["round"]:
            rounds = rounds.filter(id=options["round"])
        elif options["cycle"]:
            rounds = rounds.filter(cycle_id=options["cycle"])

        checked = 0
        mismatches = 0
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
            if obligations_total != settled_total:
                self.stderr.write(
                    f"Round {round_obj.id}: obligations {obligations_total} != settled {settled_total}"
                )
                mismatches += 1

        self.stdout.write(f"Rounds checked: {checked}")
        self.stdout.write(f"Mismatches: {mismatches}")
        if mismatches:
            raise SystemExit(1)
        self.stdout.write("Ledger integrity verified.")
