import logging

from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse

logger = logging.getLogger(__name__)


def health(request):
    return JsonResponse({"status": "ok"})


def ready(request):
    checks = {"database": _check_database(), "redis": _check_redis()}
    overall = all(v == "ok" for v in checks.values())
    status_code = 200 if overall else 503
    return JsonResponse({"status": "ok" if overall else "error", "checks": checks}, status=status_code)


def _check_database():
    try:
        connection.ensure_connection()
        return "ok"
    except Exception as exc:
        logger.exception("Database health check failed")
        return f"error: {exc!s}"


def _check_redis():
    try:
        cache.set("__health_check__", "ok", timeout=5)
        if cache.get("__health_check__") == "ok":
            return "ok"
        return "error: redis cache check failed"
    except Exception as exc:
        logger.exception("Redis health check failed")
        return f"error: {exc!s}"
