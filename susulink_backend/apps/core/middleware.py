import logging

from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)


class AuditMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request._audit_ip_address = self._get_client_ip(request)
        request._audit_user_agent = request.META.get("HTTP_USER_AGENT", "")

    def _get_client_ip(self, request):
        ip = request.META.get("REMOTE_ADDR")
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
        if forwarded:
            ip = forwarded.split(",")[0].strip()
        return ip
