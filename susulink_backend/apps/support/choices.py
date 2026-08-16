import uuid


def generate_support_reference():
    raw = uuid.uuid4().hex[:6].upper()
    return f"SUP-{raw}"


class SupportCaseCategory:
    CONTRIBUTION_ISSUE = "CONTRIBUTION_ISSUE"
    PAYOUT_ISSUE = "PAYOUT_ISSUE"
    ROOM_DISPUTE = "ROOM_DISPUTE"
    REPORT_MEMBER = "REPORT_MEMBER"
    VERIFICATION_ISSUE = "VERIFICATION_ISSUE"
    ACCOUNT_ISSUE = "ACCOUNT_ISSUE"
    OTHER = "OTHER"

    CHOICES = [
        (CONTRIBUTION_ISSUE, "Contribution Issue"),
        (PAYOUT_ISSUE, "Payout Issue"),
        (ROOM_DISPUTE, "Room Dispute"),
        (REPORT_MEMBER, "Report Member"),
        (VERIFICATION_ISSUE, "Verification Issue"),
        (ACCOUNT_ISSUE, "Account Issue"),
        (OTHER, "Other"),
    ]


class SupportCaseStatus:
    OPEN = "OPEN"
    IN_REVIEW = "IN_REVIEW"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"

    CHOICES = [
        (OPEN, "Open"),
        (IN_REVIEW, "In Review"),
        (RESOLVED, "Resolved"),
        (CLOSED, "Closed"),
    ]


class SupportCasePriority:
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"

    CHOICES = [
        (LOW, "Low"),
        (MEDIUM, "Medium"),
        (HIGH, "High"),
        (URGENT, "Urgent"),
    ]
