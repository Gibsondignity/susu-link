import logging
import uuid

from django.db import models, transaction
from django.utils import timezone

from apps.accounts.models import PROVIDER_CHOICES, PayoutAccount
from apps.audit.services import record_audit
from apps.susu.constants import SUPPORTED_PAYOUT_PROVIDERS
from apps.susu.models.financial import (
    ContributionObligation,
    ContributionRound,
    PaymentTransaction,
)
from apps.susu.models.payout import PayoutIntent
from apps.susu.models.voting import RecipientSelection
from apps.susu.providers import MockPayoutProvider

logger = logging.getLogger(__name__)

_mock_provider = MockPayoutProvider()


class PayoutPreparationError(Exception):
    pass


class PayoutPreparationService:
    @staticmethod
    def _get_supported_choice(provider_value):
        valid = {choice[0] for choice in PROVIDER_CHOICES}
        if provider_value not in valid:
            return None
        return provider_value

    @staticmethod
    def _find_verified_payout_account(user):
        accounts = PayoutAccount.objects.filter(user=user, is_verified=True)
        if not accounts.exists():
            return None
        primary = accounts.filter(is_primary=True).first()
        if primary:
            return primary
        return accounts.first()

    @staticmethod
    def _calculate_payout_amount(round_obj):
        total = PaymentTransaction.objects.filter(
            round=round_obj,
            status=PaymentTransaction.Status.SUCCESSFUL,
        ).aggregate(total=models.Sum("amount"))["total"] or 0
        return total

    @staticmethod
    def _verify_reconciliation(round_obj, expected_total):
        obligations_total = ContributionObligation.objects.filter(
            round=round_obj,
        ).aggregate(total=models.Sum("amount_due"))["total"] or 0

        settled_total = PaymentTransaction.objects.filter(
            round=round_obj,
            status=PaymentTransaction.Status.SUCCESSFUL,
        ).aggregate(total=models.Sum("amount"))["total"] or 0

        if obligations_total != settled_total:
            raise PayoutPreparationError(
                f"Financial reconciliation failed: obligations {obligations_total} != settled {settled_total}"
            )
        if settled_total != expected_total:
            raise PayoutPreparationError(
                f"Payout amount mismatch: settled {settled_total} != expected {expected_total}"
            )

    @staticmethod
    def prepare(recipient_selection_id):
        with transaction.atomic():
            selection = (
                RecipientSelection.objects.select_for_update()
                .select_related("round", "cycle", "user", "voting_result")
                .get(id=recipient_selection_id)
            )

            if selection.status != RecipientSelection.Status.SELECTED:
                raise PayoutPreparationError("Recipient selection is not in SELECTED status.")

            voting_result = selection.voting_result
            if not voting_result or not voting_result.finalized_at:
                raise PayoutPreparationError("Voting result is not finalized.")

            round_obj = selection.round
            if round_obj.status != ContributionRound.Status.AWAITING_PAYOUT:
                raise PayoutPreparationError(
                    f"Round is not awaiting payout. Current status: {round_obj.status}"
                )

            existing = (
                PayoutIntent.objects.filter(
                    recipient_selection=selection,
                    status__in=[
                        PayoutIntent.Status.PENDING,
                        PayoutIntent.Status.READY,
                        PayoutIntent.Status.BLOCKED,
                    ],
                )
                .select_for_update(skip_locked=True)
                .first()
            )
            if existing:
                return existing

            if str(selection.user_id) != str(voting_result.winner_id):
                raise PayoutPreparationError("Selected user does not match voting winner.")

            payout_account = PayoutPreparationService._find_verified_payout_account(selection.user)
            if not payout_account:
                payout_intent = PayoutIntent.objects.create(
                    recipient_selection=selection,
                    round=round_obj,
                    cycle=selection.cycle,
                    recipient=selection.user,
                    payout_account=None,
                    provider="",
                    amount=0,
                    currency="GHS",
                    status=PayoutIntent.Status.BLOCKED,
                    recipient_name_snapshot=selection.user.full_name or selection.user.phone_number,
                    account_name_snapshot="",
                    account_number_snapshot="",
                    provider_snapshot="",
                    idempotency_key=f"payout-{uuid.uuid4().hex}",
                    block_reason="VERIFIED_PAYOUT_ACCOUNT_REQUIRED",
                )
                record_audit(
                    actor=None,
                    action="PAYOUT_PREPARATION_BLOCKED",
                    resource_type="PayoutIntent",
                    resource_id=str(payout_intent.id),
                    metadata={
                        "round_id": str(round_obj.id),
                        "cycle_id": str(selection.cycle_id),
                        "recipient_selection_id": str(selection.id),
                        "reason": "VERIFIED_PAYOUT_ACCOUNT_REQUIRED",
                    },
                )
                return payout_intent

            provider_value = payout_account.provider
            if provider_value not in SUPPORTED_PAYOUT_PROVIDERS:
                payout_intent = PayoutIntent.objects.create(
                    recipient_selection=selection,
                    round=round_obj,
                    cycle=selection.cycle,
                    recipient=selection.user,
                    payout_account=payout_account,
                    provider=provider_value,
                    amount=0,
                    currency="GHS",
                    status=PayoutIntent.Status.BLOCKED,
                    recipient_name_snapshot=selection.user.full_name or selection.user.phone_number,
                    account_name_snapshot=payout_account.account_name,
                    account_number_snapshot=payout_account.account_number,
                    provider_snapshot=provider_value,
                    idempotency_key=f"payout-{uuid.uuid4().hex}",
                    block_reason="UNSUPPORTED_PAYOUT_PROVIDER",
                )
                record_audit(
                    actor=None,
                    action="PAYOUT_PREPARATION_BLOCKED",
                    resource_type="PayoutIntent",
                    resource_id=str(payout_intent.id),
                    metadata={
                        "round_id": str(round_obj.id),
                        "cycle_id": str(selection.cycle_id),
                        "recipient_selection_id": str(selection.id),
                        "reason": "UNSUPPORTED_PAYOUT_PROVIDER",
                        "provider": provider_value,
                    },
                )
                return payout_intent

            amount = PayoutPreparationService._calculate_payout_amount(round_obj)
            try:
                PayoutPreparationService._verify_reconciliation(round_obj, amount)
            except PayoutPreparationError:
                payout_intent = PayoutIntent.objects.create(
                    recipient_selection=selection,
                    round=round_obj,
                    cycle=selection.cycle,
                    recipient=selection.user,
                    payout_account=payout_account,
                    provider=provider_value,
                    amount=amount,
                    currency="GHS",
                    status=PayoutIntent.Status.BLOCKED,
                    recipient_name_snapshot=selection.user.full_name or selection.user.phone_number,
                    account_name_snapshot=payout_account.account_name,
                    account_number_snapshot=payout_account.account_number,
                    provider_snapshot=provider_value,
                    idempotency_key=f"payout-{uuid.uuid4().hex}",
                    block_reason="FINANCIAL_RECONCILIATION_REQUIRED",
                )
                record_audit(
                    actor=None,
                    action="PAYOUT_PREPARATION_BLOCKED",
                    resource_type="PayoutIntent",
                    resource_id=str(payout_intent.id),
                    metadata={
                        "round_id": str(round_obj.id),
                        "cycle_id": str(selection.cycle_id),
                        "recipient_selection_id": str(selection.id),
                        "reason": "FINANCIAL_RECONCILIATION_REQUIRED",
                        "amount": str(amount),
                    },
                )
                return payout_intent

            idempotency_key = f"payout-{selection.id.hex}-{round_obj.id.hex}"

            payout_intent = PayoutIntent.objects.create(
                recipient_selection=selection,
                round=round_obj,
                cycle=selection.cycle,
                recipient=selection.user,
                payout_account=payout_account,
                provider=provider_value,
                amount=amount,
                currency="GHS",
                status=PayoutIntent.Status.READY,
                recipient_name_snapshot=selection.user.full_name or selection.user.phone_number,
                account_name_snapshot=payout_account.account_name,
                account_number_snapshot=payout_account.account_number,
                provider_snapshot=provider_value,
                idempotency_key=idempotency_key,
                prepared_at=timezone.now(),
            )

            record_audit(
                actor=None,
                action="PAYOUT_INTENT_CREATED",
                resource_type="PayoutIntent",
                resource_id=str(payout_intent.id),
                metadata={
                    "round_id": str(round_obj.id),
                    "cycle_id": str(selection.cycle_id),
                    "recipient_selection_id": str(selection.id),
                    "payout_account_id": str(payout_account.id),
                    "amount": str(amount),
                    "currency": "GHS",
                    "provider": provider_value,
                },
            )

            logger.info(
                "Payout intent prepared: %s for recipient %s amount %s",
                payout_intent.id,
                selection.user_id,
                amount,
            )
            return payout_intent
