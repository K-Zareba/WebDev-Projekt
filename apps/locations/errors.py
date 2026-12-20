from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    """Ujednolicony format błędów: {"error": {"code", "message", "details"}}."""
    response = exception_handler(exc, context)
    if response is None:
        return None
    data = response.data
    if isinstance(data, dict) and set(data.keys()) == {"detail"}:
        message, details = str(data["detail"]), None
    else:
        message, details = "Nieprawidłowe dane wejściowe.", data
    response.data = {"error": {"code": response.status_code, "message": message, "details": details}}
    return response


class ExternalServiceError(Exception):
    pass
