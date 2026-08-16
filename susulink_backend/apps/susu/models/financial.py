import uuid

from django.db import models
from django.db.models import Q

from apps.core.models import TimeStampedModel


class ContributionRound(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        OPEN = "OPEN", "Open"
        READY_FOR_VOTING = "READY_FOR_VOTING", "Ready for Voting"
        VOTING = "VOTING", "Voting"
        AWAITING_PAYOUT = "AWAITING_PAYOUT", "Awaiting Payout"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cycle = models.ForeignKey("susu.SusuCycle", on_delete=models.PROTECT, related_name="contribution_rounds")
    round_number = models.PositiveIntegerField()
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.PENDING)
    platform_fee_snapshot = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    platform_fee_rate_snapshot = models.DecimalField(max_digits=5, decimal_places=4, default=0)
    total_pot = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    starts_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "contribution_rounds"
        indexes = [
            models.Index(fields=["cycle", "round_number"]),
            models.Index(fields=["cycle", "status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["cycle", "round_number"],
                name="contribution_rounds_unique_cycle_round_number",
            ),
            models.CheckConstraint(
                condition=Q(round_number__gte=1),
                name="contribution_rounds_round_number_positive",
            ),
        ]

    def __str__(self):
        return f"Cycle {self.cycle_id} - Round {self.round_number} ({self.status})"


class ContributionObligation(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PAID = "PAID", "Paid"
        OVERDUE = "OVERDUE", "Overdue"
        WAIVED = "WAIVED", "Waived"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    round = models.ForeignKey("susu.ContributionRound", on_delete=models.CASCADE, related_name="obligations")
    participant = models.ForeignKey("susu.CycleParticipant", on_delete=models.PROTECT, related_name="contribution_obligations")
    amount_due = models.DecimalField(max_digits=12, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    due_date = models.DateTimeField()
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "contribution_obligations"
        indexes = [
            models.Index(fields=["round", "participant"]),
            models.Index(fields=["round", "status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["round", "participant"],
                name="contribution_obligations_unique_round_participant",
            ),
            models.CheckConstraint(
                condition=Q(amount_due__gt=0),
                name="contribution_obligations_amount_due_positive",
            ),
        ]

    def __str__(self):
        return f"Round {self.round_id} - {self.participant_id} ({self.status})"


class PaymentTransaction(TimeStampedModel):
    class Provider(models.TextChoices):
        MOCK = "MOCK", "Mock"
        MTN_MOMO = "MTN_MOMO", "MTN Mobile Money"
        TELECEL_CASH = "TELECEL_CASH", "Telecel Cash"
        AT_MONEY = "AT_MONEY", "AT Money"
        BANK = "BANK", "Bank Transfer"
        CASH = "CASH", "Cash"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SUCCESSFUL = "SUCCESSFUL", "Successful"
        FAILED = "FAILED", "Failed"
        REFUNDED = "REFUNDED", "Refunded"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    round = models.ForeignKey("susu.ContributionRound", on_delete=models.PROTECT, related_name="payment_transactions")
    participant = models.ForeignKey("susu.CycleParticipant", on_delete=models.PROTECT, related_name="payment_transactions")
    obligation = models.ForeignKey("susu.ContributionObligation", on_delete=models.PROTECT, related_name="payment_transactions")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    provider = models.CharField(max_length=20, choices=Provider.choices, default=Provider.MOCK)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    transaction_reference = models.CharField(max_length=255, blank=True)
    idempotency_key = models.CharField(max_length=255, unique=True, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "payment_transactions"
        indexes = [
            models.Index(fields=["round", "participant"]),
            models.Index(fields=["round", "status"]),
            models.Index(fields=["idempotency_key"]),
        ]

    def __str__(self):
        return f"Round {self.round_id} - {self.participant_id} - {self.amount} ({self.status})"
