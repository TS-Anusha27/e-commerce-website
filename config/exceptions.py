from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """Return consistent JSON error payloads for all DRF API responses."""
    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        message = "An error occurred."
        if isinstance(detail, dict):
            if "detail" in detail:
                message = str(detail["detail"])
            else:
                first_key = next(iter(detail), None)
                if first_key:
                    val = detail[first_key]
                    if isinstance(val, list) and val:
                        message = f"{first_key}: {val[0]}" if first_key != "non_field_errors" else str(val[0])
                    else:
                        message = f"{first_key}: {val}"
        elif isinstance(detail, list) and detail:
            message = str(detail[0])

        response.data = {
            "success": False,
            "message": message,
            "errors": detail,
        }
        return response

    logger.exception("Unhandled API exception", exc_info=exc)
    return Response(
        {
            "success": False,
            "message": "An unexpected server error occurred. Please try again.",
            "errors": {},
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
