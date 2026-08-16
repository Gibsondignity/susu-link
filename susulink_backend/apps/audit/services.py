from apps.audit.models import AuditLog

SENSITIVE_METADATA_KEYS = {"password", "otp", "jwt", "token", "secret", "credential", "pin"}


def _sanitize_metadata(metadata: dict) -> dict:
    if not metadata:
        return {}
    sanitized = {}
    for key, value in metadata.items():
        if any(s in key.lower() for s in SENSITIVE_METADATA_KEYS):
            sanitized[key] = "***"
        else:
            sanitized[key] = value
    return sanitized


def record_audit(actor, action, resource_type, resource_id="", ip_address=None, user_agent="", metadata=None):
    AuditLog.objects.create(
        actor=actor,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata=_sanitize_metadata(metadata or {}),
    )
