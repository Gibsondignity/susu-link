import logging
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit
from apps.notifications.choices import NotificationType
from apps.notifications.services import NotificationService
from apps.susu.models.member import RoomMember
from apps.susu.models.payout import PayoutIntent, PayoutLedgerEntry, PayoutTransaction
from apps.susu.models.voting import RecipientSelection

logger = logging.getLogger(__name__)


class PayoutSettlementError(Exception):
    pass


def _trigger_progression(payout_transaction_id):
    try:
        from apps.susu.services.cycle_progression import CycleProgressionService

        CycleProgressionService.advance_after_successful_payout(payout_transaction_id)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Progression after payout %s failed: %s", payout_transaction_id, exc)


class PayoutSettlementService:
    @staticmethod
    def _ensure_unique_settlement(payout_intent):
        existing = PayoutTransaction.objects.filter(
            payout_intent=payout_intent,
            status__in=[PayoutTransaction.Status.SUCCEEDED, PayoutTransaction.Status.PROCESSING],
        ).first()
        if existing:
            return existing
        return None

    @staticmethod
    def _post_ledger(payout_transaction, payout_intent):
        if PayoutLedgerEntry.objects.filter(payout_transaction=payout_transaction).exists():
            return

        with transaction.atomic():
            PayoutLedgerEntry.objects.create(
                payout_transaction=payout_transaction,
                payout_intent=payout_intent,
                round=payout_intent.round,
                cycle=payout_intent.cycle,
                entry_type=PayoutLedgerEntry.EntryType.PAYOUT_SETTLEMENT,
                direction=PayoutLedgerEntry.Direction.DEBIT,
                amount=payout_intent.amount,
                currency=payout_intent.currency,
                description=f"Payout settlement for {payout_intent.recipient_name_snapshot}",
            )
            PayoutLedgerEntry.objects.create(
                payout_transaction=payout_transaction,
                payout_intent=payout_intent,
                round=payout_intent.round,
                cycle=payout_intent.cycle,
                entry_type=PayoutLedgerEntry.EntryType.PAYOUT_CLEARING,
                direction=PayoutLedgerEntry.Direction.CREDIT,
                amount=payout_intent.amount,
                currency=payout_intent.currency,
                description=f"Payout clearing for {payout_intent.recipient_name_snapshot}",
            )

            record_audit(
                actor=None,
                action="PAYOUT_LEDGER_POSTED",
                resource_type="PayoutLedgerEntry",
                resource_id=str(payout_transaction.id),
                metadata={
                    "payout_transaction_id": str(payout_transaction.id),
                    "payout_intent_id": str(payout_intent.id),
                    "amount": str(payout_intent.amount),
                    "currency": payout_intent.currency,
                },
            )

    @staticmethod
    def process_success(payout_intent_id, provider_reference, amount, currency, metadata=None):
        with transaction.atomic():
            payout_intent = (
                PayoutIntent.objects.select_for_update()
                .select_related("round", "cycle", "recipient", "recipient_selection")
                .get(id=payout_intent_id)
            )

            if payout_intent.status not in (PayoutIntent.Status.PROCESSING, PayoutIntent.Status.READY, PayoutIntent.Status.SUCCEEDED):
                raise PayoutSettlementError(
                    f"Payout intent is not in a settlement-eligible state. Current status: {payout_intent.status}"
                )

            if str(provider_reference) != str(payout_intent.provider_reference):
                raise PayoutSettlementError("Provider reference mismatch.")

            try:
                expected_amount = Decimal(str(payout_intent.amount))
                received_amount = Decimal(str(amount))
            except (ValueError, TypeError) as exc:
                raise PayoutSettlementError(f"Invalid amount: {amount}") from exc

            if received_amount != expected_amount:
                raise PayoutSettlementError(
                    f"Amount mismatch: expected {expected_amount}, received {received_amount}"
                )

            if str(currency) != str(payout_intent.currency):
                raise PayoutSettlementError(
                    f"Currency mismatch: expected {payout_intent.currency}, received {currency}"
                )

            if payout_intent.recipient_id != payout_intent.recipient_selection.user_id:
                raise PayoutSettlementError("Payout intent recipient does not match selection.")

            existing = PayoutSettlementService._ensure_unique_settlement(payout_intent)
            if existing and existing.status == PayoutTransaction.Status.SUCCEEDED:
                return existing

            settlement = existing
            if not settlement:
                settlement = PayoutTransaction.objects.create(
                    payout_intent=payout_intent,
                    recipient_selection=payout_intent.recipient_selection,
                    provider=payout_intent.provider,
                    provider_reference=provider_reference,
                    amount=amount,
                    currency=currency,
                    status=PayoutTransaction.Status.SUCCEEDED,
                    settled_at=timezone.now(),
                    metadata=metadata or {},
                )
            else:
                settlement.status = PayoutTransaction.Status.SUCCEEDED
                settlement.settled_at = timezone.now()
                settlement.save(update_fields=["status", "settled_at", "updated_at"])

            payout_intent.status = PayoutIntent.Status.SUCCEEDED
            payout_intent.save(update_fields=["status", "updated_at"])

            selection = payout_intent.recipient_selection
            RecipientSelection.objects.filter(pk=selection.pk).update(
                payout_settled_at=timezone.now()
            )

            PayoutSettlementService._post_ledger(settlement, payout_intent)

            record_audit(
                actor=None,
                action="PAYOUT_SETTLED",
                resource_type="PayoutTransaction",
                resource_id=str(settlement.id),
                metadata={
                    "payout_intent_id": str(payout_intent.id),
                    "recipient_selection_id": str(selection.id),
                    "provider_reference": provider_reference,
                    "amount": str(amount),
                    "currency": currency,
                },
            )

            room = payout_intent.cycle.room
            recipient = payout_intent.recipient
            NotificationService.create(
                user=recipient,
                notification_type=NotificationType.PAYOUT_SUCCESSFUL,
                title="Payout successful",
                message=f"Your {amount} {currency} susu payout was successful.",
                data={
                    "room_id": str(room.id),
                    "cycle_id": str(payout_intent.cycle_id),
                    "round_id": str(payout_intent.round_id),
                },
                event_key=f"PAYOUT_SUCCESSFUL:{payout_intent.id}",
            )

            for member in room.memberships.filter(status=RoomMember.Status.ACTIVE).exclude(user=recipient):
                NotificationService.create(
                    user=member.user,
                    notification_type=NotificationType.PAYOUT_SUCCESSFUL,
                    title="Payout completed",
                    message=f"Payout to {recipient.full_name or recipient.phone_number} for {room.name} was completed.",
                    data={
                        "room_id": str(room.id),
                        "cycle_id": str(payout_intent.cycle_id),
                        "round_id": str(payout_intent.round_id),
                    },
                    event_key=f"PAYOUT_SUCCESSFUL:{payout_intent.id}:{member.user_id}",
                )

            logger.info(
                "Payout settled: intent=%s transaction=%s ref=%s",
                payout_intent.id,
                settlement.id,
                provider_reference,
            )

            transaction.on_commit(
                lambda: _trigger_progression(str(settlement.id))
            )

            return settlement

    @staticmethod
    def process_failure(payout_intent_id, provider_reference, failure_code, failure_reason=""):
        with transaction.atomic():
            payout_intent = (
                PayoutIntent.objects.select_for_update()
                .select_related("recipient_selection")
                .get(id=payout_intent_id)
            )

            if payout_intent.status == PayoutIntent.Status.SUCCEEDED:
                raise PayoutSettlementError("Cannot fail an already succeeded payout.")

            payout_intent.status = PayoutIntent.Status.FAILED
            payout_intent.failure_reason = failure_reason[:255]
            payout_intent.provider_reference = provider_reference or payout_intent.provider_reference
            payout_intent.save(update_fields=["status", "failure_reason", "provider_reference", "updated_at"])

            settlement = PayoutTransaction.objects.filter(
                payout_intent=payout_intent,
                provider_reference=provider_reference,
            ).first()
            if not settlement:
                settlement = PayoutTransaction.objects.create(
                    payout_intent=payout_intent,
                    recipient_selection=payout_intent.recipient_selection,
                    provider=payout_intent.provider,
                    provider_reference=provider_reference,
                    amount=payout_intent.amount,
                    currency=payout_intent.currency,
                    status=PayoutTransaction.Status.FAILED,
                    failure_code=failure_code[:100],
                    failure_reason=failure_reason[:255],
                    metadata={"failed_at": timezone.now().isoformat()},
                )
            else:
                settlement.status = PayoutTransaction.Status.FAILED
                settlement.failure_code = failure_code[:100]
                settlement.failure_reason = failure_reason[:255]
                settlement.save(update_fields=["status", "failure_code", "failure_reason", "updated_at"])

            record_audit(
                actor=None,
                action="PAYOUT_FAILED",
                resource_type="PayoutIntent",
                resource_id=str(payout_intent.id),
                metadata={
                    "payout_intent_id": str(payout_intent.id),
                    "provider_reference": provider_reference,
                    "failure_code": failure_code,
                    "failure_reason": failure_reason,
                },
            )

            NotificationService.create(
                user=payout_intent.recipient,
                notification_type=NotificationType.PAYOUT_FAILED,
                title="Payout failed",
                message=f"Your {payout_intent.amount} {payout_intent.currency} susu payout failed.",
                data={
                    "room_id": str(payout_intent.cycle.room_id),
                    "cycle_id": str(payout_intent.cycle_id),
                    "round_id": str(payout_intent.round_id),
                },
                event_key=f"PAYOUT_FAILED:{payout_intent.id}",
            )

            logger.warning(
                "Payout failed: intent=%s reason=%s",
                payout_intent.id,
                failure_reason,
            )
            return settlement

    @staticmethod
    def process_review(payout_intent_id, reason):
        with transaction.atomic():
            payout_intent = PayoutIntent.objects.select_for_update().get(id=payout_intent_id)

            if payout_intent.status == PayoutIntent.Status.SUCCEEDED:
                raise PayoutSettlementError("Cannot mark an already succeeded payout as requiring review.")

            payout_intent.status = PayoutIntent.Status.REQUIRES_REVIEW
            payout_intent.failure_reason = reason[:255]
            payout_intent.save(update_fields=["status", "failure_reason", "updated_at"])

            record_audit(
                actor=None,
                action="PAYOUT_REQUIRES_REVIEW",
                resource_type="PayoutIntent",
                resource_id=str(payout_intent.id),
                metadata={"reason": reason},
            )

            logger.warning("Payout requires review: intent=%s reason=%s", payout_intent.id, reason)
            return payout_intent
