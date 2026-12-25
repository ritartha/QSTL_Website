"""One error envelope for every API failure: {"error": {"code", "message", "fields"}}."""
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.views import exception_handler


def _flatten(detail):
    if isinstance(detail, dict):
        return {k: _flatten(v) for k, v in detail.items()}
    if isinstance(detail, list):
        return [_flatten(v) if isinstance(v, (dict, list)) else str(v) for v in detail]
    return str(detail)


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    fields = {}
    if isinstance(exc, ValidationError):
        code, message = "validation_error", "Please correct the highlighted fields."
        data = _flatten(response.data)
        fields = data if isinstance(data, dict) else {"non_field_errors": data}
    else:
        detail = response.data.get("detail", "Request failed.") if isinstance(response.data, dict) else str(response.data)
        message = str(detail)
        code = {
            status.HTTP_401_UNAUTHORIZED: "not_authenticated",
            status.HTTP_403_FORBIDDEN: "permission_denied",
            status.HTTP_404_NOT_FOUND: "not_found",
            status.HTTP_405_METHOD_NOT_ALLOWED: "method_not_allowed",
            status.HTTP_429_TOO_MANY_REQUESTS: "throttled",
        }.get(response.status_code, "error")
    response.data = {"error": {"code": code, "message": message, "fields": fields}}
    return response
