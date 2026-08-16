import logging

from django.db import transaction

from apps.audit.services import record_audit
from apps.notifications.choices import NotificationType
from apps.notifications.services import NotificationService
from apps.susu.models.payout import PayoutIntent, PayoutTransaction
from apps.susu.providers import MockPayoutProvider

logger = logging.getLogger(__name__)

_mock_provider = MockPayoutProvider()


class PayoutExecutionError(Exception):
    pass


class PayoutExecutionService:
    @staticmethod
    def _validate_execution(payout_intent):
        if payout_intent.status != PayoutIntent.Status.READY:
            raise PayoutExecutionError(
                f"Payout intent is not ready for execution. Current status: {payout_intent.status}"
            )
        if not payout_intent.payout_account:
            raise PayoutExecutionError("Payout intent has no payout account.")
        if payout_intent.amount <= 0:
            raise PayoutExecutionError("Payout amount must be greater than zero.")
        if payout_intent.recipient_id != payout_intent.recipient_selection.user_id:
            raise PayoutExecutionError("Payout intent recipient does not match selection.")

    @staticmethod
    def execute(payout_intent_id):
        with transaction.atomic():
            payout_intent = (
                PayoutIntent.objects.select_for_update()
                .select_related("round", "cycle", "recipient", "payout_account", "recipient_selection")
                .get(id=payout_intent_id)
            )

            if payout_intent.status == PayoutIntent.Status.PROCESSING:
                existing_settlement = PayoutTransaction.objects.filter(
                    payout_intent=payout_intent,
                    status__in=[PayoutTransaction.Status.PROCESSING, PayoutTransaction.Status.SUCCEEDED],
                ).first()
                if existing_settlement:
                    return payout_intent, existing_settlement
                return payout_intent, None

            PayoutExecutionService._validate_execution(payout_intent)

            provider_response = _mock_provider.initiate_payout(payout_intent)
            provider_reference = provider_response.get("provider_reference", "")
            if not provider_reference:
                raise PayoutExecutionError("Provider did not return a reference.")

            if PayoutTransaction.objects.filter(provider_reference=provider_reference).exists():
                raise PayoutExecutionError("Provider reference already exists.")

            payout_intent.status = PayoutIntent.Status.PROCESSING
            payout_intent.provider_reference = provider_reference
            payout_intent.save(update_fields=["status", "provider_reference", "updated_at"])

            settlement = PayoutTransaction.objects.create(
                payout_intent=payout_intent,
                recipient_selection=payout_intent.recipient_selection,
                provider=payout_intent.provider,
                provider_reference=provider_reference,
                amount=payout_intent.amount,
                currency=payout_intent.currency,
                status=PayoutTransaction.Status.PROCESSING,
                metadata={
                    "payout_intent_id": str(payout_intent.id),
                    "recipient_id": str(payout_intent.recipient_id),
                    "round_id": str(payout_intent.round_id),
                    "cycle_id": str(payout_intent.cycle_id),
                },
            )

            record_audit(
                actor=None,
                action="PAYOUT_PROCESSING",
                resource_type="PayoutIntent",
                resource_id=str(payout_intent.id),
                metadata={
                    "payout_transaction_id": str(settlement.id),
                    "provider_reference": provider_reference,
                    "amount": str(payout_intent.amount),
                    "currency": payout_intent.currency,
                    "provider": payout_intent.provider,
                },
            )

            NotificationService.create(
                user=payout_intent.recipient,
                notification_type=NotificationType.PAYOUT_PROCESSING,
                title="Payout processing",
                message=f"Your {payout_intent.amount} {payout_intent.currency} susu payout is being processed.",
                data={
                    "room_id": str(payout_intent.cycle.room_id),
                    "cycle_id": str(payout_intent.cycle_id),
                    "round_id": str(payout_intent.round_id),
                },
                event_key=f"PAYOUT_PROCESSING:{payout_intent.id}",
            )

            logger.info(
                "Payout execution started: intent=%s transaction=%s ref=%s",
                payout_intent.id,
                settlement.id,
                provider_reference,
            )
            return payout_intent, settlement
