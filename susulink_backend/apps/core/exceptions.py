import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        if isinstance(response.data, dict) and "detail" in response.data:
            detail = response.data["detail"]
            message = str(detail)
            errors = {}
            if hasattr(detail, "code"):
                errors = {"code": detail.code}
        elif isinstance(response.data, list):
            message = "Validation error."
            errors = {"non_field_errors": response.data}
        else:
            message = "Validation error."
            errors = response.data

        response.data = {
            "success": False,
            "message": message,
            "errors": errors,
        }

    else:
        logger.exception("Unhandled exception")
        response = Response(
            {
                "success": False,
                "message": "An unexpected error occurred.",
                "errors": {},
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return response
