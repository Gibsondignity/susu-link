import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.accounts.models import PROVIDER_CHOICES
from apps.core.models import TimeStampedModel


class PayoutIntent(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        READY = "READY", "Ready"
        PROCESSING = "PROCESSING", "Processing"
        SUCCEEDED = "SUCCEEDED", "Succeeded"
        FAILED = "FAILED", "Failed"
        REQUIRES_REVIEW = "REQUIRES_REVIEW", "Requires Review"
        BLOCKED = "BLOCKED", "Blocked"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient_selection = models.ForeignKey(
        "susu.RecipientSelection",
        on_delete=models.PROTECT,
        related_name="payout_intents",
    )
    round = models.ForeignKey("susu.ContributionRound", on_delete=models.PROTECT, related_name="payout_intents")
    cycle = models.ForeignKey("susu.SusuCycle", on_delete=models.PROTECT, related_name="payout_intents")
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payout_intents")
    payout_account = models.ForeignKey(
        "accounts.PayoutAccount",
        on_delete=models.PROTECT,
        related_name="payout_intents",
        null=True,
        blank=True,
    )
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="GHS")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    recipient_name_snapshot = models.CharField(max_length=255)
    account_name_snapshot = models.CharField(max_length=255)
    account_number_snapshot = models.CharField(max_length=100)
    provider_snapshot = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    provider_reference = models.CharField(max_length=255, blank=True)
    idempotency_key = models.CharField(max_length=255, unique=True, db_index=True)
    prepared_at = models.DateTimeField(null=True, blank=True)
    block_reason = models.CharField(max_length=100, blank=True)
    failure_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "payout_intents"
        indexes = [
            models.Index(fields=["recipient_selection", "status"]),
            models.Index(fields=["round", "status"]),
            models.Index(fields=["recipient", "status"]),
            models.Index(fields=["idempotency_key"]),
            models.Index(fields=["provider", "provider_reference"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["recipient_selection"],
                condition=Q(status__in=["PENDING", "READY", "BLOCKED", "PROCESSING"]),
                name="payout_intents_one_active_per_selection",
            ),
        ]

    def __str__(self):
        return f"PayoutIntent {self.id} - Round {self.round_id} - {self.recipient_name_snapshot} ({self.status})"

    @property
    def masked_account_number(self):
        number = self.account_number_snapshot
        if len(number) <= 6:
            return number
        return f"{number[:3]} XXX {number[-4:]}"


class PayoutTransaction(TimeStampedModel):
    class Status(models.TextChoices):
        PROCESSING = "PROCESSING", "Processing"
        SUCCEEDED = "SUCCEEDED", "Succeeded"
        FAILED = "FAILED", "Failed"
        REQUIRES_REVIEW = "REQUIRES_REVIEW", "Requires Review"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payout_intent = models.ForeignKey("susu.PayoutIntent", on_delete=models.PROTECT, related_name="settlements")
    recipient_selection = models.ForeignKey(
        "susu.RecipientSelection", on_delete=models.PROTECT, related_name="payout_settlements"
    )
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    provider_reference = models.CharField(max_length=255, unique=True, db_index=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="GHS")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PROCESSING)
    settled_at = models.DateTimeField(null=True, blank=True)
    failure_code = models.CharField(max_length=100, blank=True)
    failure_reason = models.CharField(max_length=255, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "payout_transactions"
        indexes = [
            models.Index(fields=["payout_intent", "status"]),
            models.Index(fields=["provider", "provider_reference"]),
            models.Index(fields=["settled_at"]),
        ]

    def __str__(self):
        return f"PayoutTransaction {self.id} - {self.provider_reference} ({self.status})"


class PayoutLedgerEntry(TimeStampedModel):
    class EntryType(models.TextChoices):
        PAYOUT_SETTLEMENT = "PAYOUT_SETTLEMENT", "Payout Settlement"
        PAYOUT_CLEARING = "PAYOUT_CLEARING", "Payout Clearing"

    class Direction(models.TextChoices):
        DEBIT = "DEBIT", "Debit"
        CREDIT = "CREDIT", "Credit"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payout_transaction = models.ForeignKey(
        "susu.PayoutTransaction", on_delete=models.PROTECT, related_name="ledger_entries"
    )
    payout_intent = models.ForeignKey("susu.PayoutIntent", on_delete=models.PROTECT, related_name="ledger_entries")
    round = models.ForeignKey("susu.ContributionRound", on_delete=models.PROTECT, related_name="payout_ledger_entries")
    cycle = models.ForeignKey("susu.SusuCycle", on_delete=models.PROTECT, related_name="payout_ledger_entries")
    entry_type = models.CharField(max_length=30, choices=EntryType.choices)
    direction = models.CharField(max_length=10, choices=Direction.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="GHS")
    description = models.CharField(max_length=255, blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "payout_ledger_entries"
        indexes = [
            models.Index(fields=["payout_transaction"]),
            models.Index(fields=["round", "entry_type"]),
        ]

    def __str__(self):
        return f"PayoutLedgerEntry {self.id} - {self.entry_type} {self.direction} {self.amount}"
