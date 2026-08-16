import logging

from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit
from apps.notifications.choices import NotificationType
from apps.notifications.services import NotificationService
from apps.susu.models.cycle import SusuCycle
from apps.susu.models.financial import (
    ContributionObligation,
    ContributionRound,
)
from apps.susu.models.member import RoomMember
from apps.susu.models.participant import CycleParticipant
from apps.susu.models.payout import PayoutIntent, PayoutTransaction
from apps.susu.models.room import SusuRoom
from apps.susu.models.voting import RecipientSelection

logger = logging.getLogger(__name__)


class CycleProgressionError(Exception):
    pass


class CycleProgressionService:
    @staticmethod
    def _get_successful_recipient_count(cycle):
        return RecipientSelection.objects.filter(
            cycle=cycle,
            status=RecipientSelection.Status.SELECTED,
            payout_settled_at__isnull=False,
        ).count()

    @staticmethod
    def _get_completed_round_count(cycle):
        return ContributionRound.objects.filter(
            cycle=cycle,
            status=ContributionRound.Status.COMPLETED,
        ).count()

    @staticmethod
    def _create_next_round(cycle, next_round_number):
        now = timezone.now()
        round_obj = ContributionRound.objects.create(
            cycle=cycle,
            round_number=next_round_number,
            status=ContributionRound.Status.OPEN,
            platform_fee_snapshot=0,
            platform_fee_rate_snapshot=0,
            total_pot=cycle.contribution_amount_snapshot * cycle.member_count_snapshot,
            starts_at=now,
        )

        participants = CycleParticipant.objects.filter(cycle=cycle).select_for_update()
        obligation_objs = []
        for participant in participants:
            obligation_objs.append(
                ContributionObligation(
                    round=round_obj,
                    participant=participant,
                    amount_due=cycle.contribution_amount_snapshot,
                    status=ContributionObligation.Status.PENDING,
                    due_date=now + timezone.timedelta(days=7),
                )
            )
        ContributionObligation.objects.bulk_create(obligation_objs, ignore_conflicts=True)

        for participant in participants:
            NotificationService.create(
                user=participant.user,
                notification_type=NotificationType.CONTRIBUTION_DUE,
                title="Contribution due",
                message=f"Your {cycle.contribution_amount_snapshot} contribution for {cycle.room.name} is due.",
                data={
                    "room_id": str(cycle.room_id),
                    "cycle_id": str(cycle.id),
                    "round_id": str(round_obj.id),
                },
                event_key=f"CONTRIBUTION_DUE:{round_obj.id}:{participant.user_id}",
            )

        return round_obj

    @staticmethod
    def _complete_cycle(cycle):
        if cycle.status == SusuCycle.Status.COMPLETED:
            return cycle

        cycle.status = SusuCycle.Status.COMPLETED
        cycle.completed_at = timezone.now()
        cycle.save()

        room = cycle.room
        if room.status != SusuRoom.Status.COMPLETED:
            room.status = SusuRoom.Status.COMPLETED
            room.save()

        for member in room.memberships.filter(status=RoomMember.Status.ACTIVE):
            NotificationService.create(
                user=member.user,
                notification_type=NotificationType.CYCLE_COMPLETED,
                title="Cycle completed",
                message=f"{room.name} Cycle {cycle.cycle_number} has been completed successfully.",
                data={
                    "room_id": str(room.id),
                    "cycle_id": str(cycle.id),
                },
                event_key=f"CYCLE_COMPLETED:{cycle.id}:{member.user_id}",
            )

        record_audit(
            actor=None,
            action="CYCLE_COMPLETED",
            resource_type="SusuCycle",
            resource_id=str(cycle.id),
            metadata={
                "cycle_number": cycle.cycle_number,
                "room_id": str(room.id),
                "member_count": cycle.member_count_snapshot,
            },
        )
        return cycle

    @staticmethod
    def advance_after_successful_payout(payout_transaction_id):
        with transaction.atomic():
            try:
                settlement = (
                    PayoutTransaction.objects.select_for_update()
                    .select_related(
                        "payout_intent__round__cycle__room",
                        "recipient_selection__cycle_participant",
                    )
                    .get(id=payout_transaction_id, status=PayoutTransaction.Status.SUCCEEDED)
                )
            except PayoutTransaction.DoesNotExist:
                raise CycleProgressionError("Successful payout transaction not found.")

            payout_intent = settlement.payout_intent
            round_obj = payout_intent.round
            cycle = round_obj.cycle

            if round_obj.status == ContributionRound.Status.COMPLETED:
                return round_obj, cycle, "already_completed"

            if round_obj.status != ContributionRound.Status.AWAITING_PAYOUT:
                raise CycleProgressionError(
                    f"Round is not awaiting payout. Current status: {round_obj.status}"
                )

            if payout_intent.status != PayoutIntent.Status.SUCCEEDED:
                raise CycleProgressionError(
                    f"Payout intent is not succeeded. Current status: {payout_intent.status}"
                )

            round_obj.status = ContributionRound.Status.COMPLETED
            round_obj.completed_at = timezone.now()
            round_obj.save()

            selection = settlement.recipient_selection
            RecipientSelection.objects.filter(pk=selection.pk).update(
                payout_settled_at=timezone.now()
            )

            record_audit(
                actor=None,
                action="ROUND_COMPLETED",
                resource_type="ContributionRound",
                resource_id=str(round_obj.id),
                metadata={
                    "cycle_id": str(cycle.id),
                    "round_number": round_obj.round_number,
                    "recipient_user_id": str(selection.user_id),
                    "payout_transaction_id": str(settlement.id),
                },
            )

            record_audit(
                actor=None,
                action="CYCLE_PARTICIPANT_RECEIVED",
                resource_type="RecipientSelection",
                resource_id=str(selection.id),
                metadata={
                    "cycle_id": str(cycle.id),
                    "round_id": str(round_obj.id),
                    "user_id": str(selection.user_id),
                    "payout_transaction_id": str(settlement.id),
                },
            )

            successful_recipients = CycleProgressionService._get_successful_recipient_count(cycle)
            completed_rounds = CycleProgressionService._get_completed_round_count(cycle)

            if successful_recipients >= cycle.member_count_snapshot:
                CycleProgressionService._complete_cycle(cycle)
                return round_obj, cycle, "cycle_completed"

            next_round_number = round_obj.round_number + 1
            if next_round_number > cycle.member_count_snapshot:
                raise CycleProgressionError(
                    f"Next round number {next_round_number} exceeds member count {cycle.member_count_snapshot}."
                )

            CycleProgressionService._create_next_round(cycle, next_round_number)

            room = cycle.room
            for member in room.memberships.filter(status=RoomMember.Status.ACTIVE):
                NotificationService.create(
                    user=member.user,
                    notification_type=NotificationType.NEXT_ROUND_OPENED,
                    title=f"Round {next_round_number} now open",
                    message=f"Round {next_round_number} of {room.name} is now open.",
                    data={
                        "room_id": str(room.id),
                        "cycle_id": str(cycle.id),
                        "round_id": str(next_round_number),
                    },
                    event_key=f"NEXT_ROUND_OPENED:{cycle.id}:{next_round_number}:{member.user_id}",
                )

            record_audit(
                actor=None,
                action="NEXT_ROUND_OPENED",
                resource_type="ContributionRound",
                resource_id=str(round_obj.id),
                metadata={
                    "cycle_id": str(cycle.id),
                    "next_round_number": next_round_number,
                    "completed_rounds": completed_rounds + 1,
                },
            )

            record_audit(
                actor=None,
                action="ROUND_OBLIGATIONS_CREATED",
                resource_type="ContributionRound",
                resource_id=str(round_obj.id),
                metadata={
                    "cycle_id": str(cycle.id),
                    "round_number": next_round_number,
                    "participant_count": cycle.member_count_snapshot,
                },
            )

            return round_obj, cycle, "next_round_opened"
