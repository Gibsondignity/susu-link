import logging

from django.utils import timezone

from apps.audit.services import record_audit
from apps.notifications.choices import NotificationType
from apps.notifications.services import NotificationService
from apps.support.choices import SupportCasePriority, SupportCaseStatus

logger = logging.getLogger(__name__)


class SupportService:
    @staticmethod
    def create_case(user, category, subject, description, room=None, cycle=None, round=None, reported_user=None, priority=None):
        from apps.support.models import SupportCase
        from apps.support.utils import generate_support_reference

        reference = generate_support_reference()
        while SupportCase.objects.filter(reference=reference).exists():
            reference = generate_support_reference()

        case = SupportCase.objects.create(
            user=user,
            room=room,
            cycle=cycle,
            round=round,
            category=category,
            subject=subject,
            description=description,
            priority=priority or SupportCasePriority.MEDIUM,
            reported_user=reported_user,
            reference=reference,
        )

        record_audit(
            actor=user,
            action="SUPPORT_CASE_CREATED",
            resource_type="SupportCase",
            resource_id=str(case.id),
            metadata={"reference": reference, "category": category},
        )

        NotificationService.create(
            user=user,
            notification_type=NotificationType.SUPPORT_CASE_CREATED,
            title="Support case created",
            message=f"Your support case {reference} has been created.",
            data={"case_id": str(case.id), "reference": reference},
            event_key=f"SUPPORT_CASE_CREATED:{case.id}",
            actor=user,
        )

        return case

    @staticmethod
    def add_message(case, sender, message, is_staff_reply=False):
        from apps.support.models import SupportCaseMessage

        if not is_staff_reply and case.user_id != sender.id:
            raise ValueError("Only the case owner can reply.")

        if case.status not in (SupportCaseStatus.OPEN, SupportCaseStatus.IN_REVIEW):
            raise ValueError("Cannot reply to a closed case.")

        msg = SupportCaseMessage.objects.create(
            case=case,
            sender=sender,
            message=message,
            is_staff_reply=is_staff_reply,
        )

        record_audit(
            actor=sender,
            action="SUPPORT_CASE_MESSAGE_ADDED",
            resource_type="SupportCaseMessage",
            resource_id=str(msg.id),
            metadata={"case_id": str(case.id), "is_staff_reply": is_staff_reply},
        )

        if is_staff_reply:
            NotificationService.create(
                user=case.user,
                notification_type=NotificationType.SUPPORT_CASE_REPLIED,
                title="Support case updated",
                message=f"Staff replied to your support case {case.reference}.",
                data={"case_id": str(case.id), "reference": case.reference},
                event_key=f"SUPPORT_CASE_REPLIED:{case.id}:{msg.id}",
                actor=sender,
            )

        return msg

    @staticmethod
    def update_status(case, new_status, assigned_to=None, resolution_note="", actor=None):
        from apps.support.models import SupportCase

        old_status = case.status
        if old_status == new_status:
            return case

        case.status = new_status
        if assigned_to is not None:
            case.assigned_to = assigned_to
        if resolution_note:
            case.resolution_note = resolution_note
        if new_status == SupportCaseStatus.RESOLVED:
            case.resolved_at = timezone.now()
        case.save()

        record_audit(
            actor=actor,
            action="SUPPORT_CASE_STATUS_CHANGED",
            resource_type="SupportCase",
            resource_id=str(case.id),
            metadata={"old_status": old_status, "new_status": new_status, "reference": case.reference},
        )

        if new_status == SupportCaseStatus.RESOLVED:
            NotificationService.create(
                user=case.user,
                notification_type=NotificationType.SUPPORT_CASE_RESOLVED,
                title="Support case resolved",
                message=f"Your support case {case.reference} has been resolved.",
                data={"case_id": str(case.id), "reference": case.reference},
                event_key=f"SUPPORT_CASE_RESOLVED:{case.id}",
                actor=actor,
            )

        return case
