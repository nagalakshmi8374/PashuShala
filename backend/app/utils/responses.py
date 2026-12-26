from flask import jsonify


def success_response(data=None, message: str = "Success", status_code: int = 200, metadata: dict | None = None):
    payload = {
        "success": True,
        "message": message,
        "data": data,
    }
    if metadata is not None:
        payload["metadata"] = metadata
    return jsonify(payload), status_code


def error_response(
    message: str,
    error_code: str = "BAD_REQUEST",
    status_code: int = 400,
    field_errors: dict | None = None,
):
    payload = {
        "success": False,
        "error_code": error_code,
        "message": message,
    }
    if field_errors:
        payload["field_errors"] = field_errors
    return jsonify(payload), status_code


class APIError(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = 400,
        error_code: str = "BAD_REQUEST",
        field_errors: dict | None = None,
    ):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.field_errors = field_errors
