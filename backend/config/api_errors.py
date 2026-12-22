"""One JSON error shape for DRF endpoints."""

import logging

from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled API error", exc_info=exc)
        return Response(
            {"error": {"code": "server_error", "message": "Server error."}},
            status=500,
        )

    details = response.data
    if isinstance(details, dict) and "detail" in details:
        message = str(details["detail"])
        details = None
    else:
        message = "Invalid request."

    code = getattr(exc, "default_code", "request_error")
    error = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    response.data = {"error": error}
    return response
