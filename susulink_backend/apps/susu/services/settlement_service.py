import logging
import uuid

from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit
from apps.notifications.choices import NotificationType
from apps.notifications.services import NotificationService
from apps.susu.models.financial import ContributionObligation, PaymentTransaction

logger = logging.getLogger(__name__)


class MockPaymentSettlementService:
    @staticmethod
    def settle_contribution(round_id, participant_id, idempotency_key=None):
        with transaction.atomic():
            obligation = ContributionObligation.objects.select_for_update().get(
                round_id=round_id,
                participant_id=participant_id,
            )
            if obligation.status == ContributionObligation.Status.PAID:
                return obligation, False

            if idempotency_key:
                existing = PaymentTransaction.objects.filter(idempotency_key=idempotency_key).first()
                if existing:
                    if existing.status == PaymentTransaction.Status.SUCCESSFUL:
                        return obligation, False
                    raise ValueError("Idempotency key already used with different transaction.")

            transaction_ref = f"MOCK-{uuid.uuid4().hex[:12].upper()}"
            payment = PaymentTransaction.objects.create(
                round=obligation.round,
                participant=obligation.participant,
                obligation=obligation,
                amount=obligation.amount_due,
                provider=PaymentTransaction.Provider.MOCK,
                status=PaymentTransaction.Status.SUCCESSFUL,
                transaction_reference=transaction_ref,
                idempotency_key=idempotency_key or f"MOCK-{uuid.uuid4().hex}",
                processed_at=timezone.now(),
            )

            obligation.amount_paid = obligation.amount_due
            obligation.status = ContributionObligation.Status.PAID
            obligation.paid_at = timezone.now()
            obligation.save()

            record_audit(
                actor=None,
                action="CONTRIBUTION_PAID",
                resource_type="ContributionObligation",
                resource_id=str(obligation.id),
                metadata={"round_id": str(round_id), "participant_id": str(participant_id), "transaction_id": str(payment.id)},
            )

            room = obligation.round.cycle.room
            NotificationService.create(
                user=obligation.participant.user,
                notification_type=NotificationType.CONTRIBUTION_SUCCESSFUL,
                title="Contribution successful",
                message=f"Your {obligation.amount_due} contribution to {room.name} was successful.",
                data={
                    "room_id": str(room.id),
                    "cycle_id": str(obligation.round.cycle_id),
                    "round_id": str(obligation.round_id),
                },
                event_key=f"CONTRIBUTION_SUCCESSFUL:{payment.id}",
            )
            return obligation, True
