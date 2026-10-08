"""
YANTRAASTRA Standardized Error Handling
Provides uniform JSON responses for all standard HTTP errors and application exceptions.
Never leaks stack traces, secrets, or internal server paths in production.
"""

from typing import Dict, Any, Optional
from flask import jsonify, Blueprint
from werkzeug.exceptions import HTTPException


class APIError(Exception):
    """Base API exception supporting standard error payloads."""
    status_code: int = 400
    error_code: str = "BAD_REQUEST"

    def __init__(self, message: str, details: Optional[Any] = None, status_code: Optional[int] = None):
        super().__init__(message)
        self.message = message
        self.details = details
        if status_code is not None:
            self.status_code = status_code


class BadRequestError(APIError):
    status_code = 400
    error_code = "BAD_REQUEST"


class UnauthorizedError(APIError):
    status_code = 401
    error_code = "UNAUTHORIZED"


class ForbiddenError(APIError):
    status_code = 403
    error_code = "FORBIDDEN"


class NotFoundError(APIError):
    status_code = 404
    error_code = "NOT_FOUND"


class ConflictError(APIError):
    status_code = 409
    error_code = "CONFLICT"


class ValidationError(APIError):
    status_code = 422
    error_code = "UNPROCESSABLE_ENTITY"


class InternalServerError(APIError):
    status_code = 500
    error_code = "INTERNAL_SERVER_ERROR"


def create_error_response(message: str, error_code: str, status_code: int, details: Optional[Any] = None):
    payload = {
        "error": {
            "code": error_code,
            "message": message,
            "status": status_code,
        }
    }
    if details is not None:
        payload["error"]["details"] = details
    return jsonify(payload), status_code


def register_error_handlers(app):
    """Registers global error handlers on the Flask app."""

    @app.errorhandler(APIError)
    def handle_api_error(err: APIError):
        return create_error_response(
            message=err.message,
            error_code=err.error_code,
            status_code=err.status_code,
            details=err.details,
        )

    @app.errorhandler(400)
    def handle_400(err):
        msg = getattr(err, "description", "Bad request.")
        return create_error_response(msg, "BAD_REQUEST", 400)

    @app.errorhandler(401)
    def handle_401(err):
        msg = getattr(err, "description", "Authentication required.")
        return create_error_response(msg, "UNAUTHORIZED", 401)

    @app.errorhandler(403)
    def handle_403(err):
        msg = getattr(err, "description", "Insufficient permissions.")
        return create_error_response(msg, "FORBIDDEN", 403)

    @app.errorhandler(404)
    def handle_404(err):
        msg = getattr(err, "description", "Resource not found.")
        return create_error_response(msg, "NOT_FOUND", 404)

    @app.errorhandler(409)
    def handle_409(err):
        msg = getattr(err, "description", "Resource conflict.")
        return create_error_response(msg, "CONFLICT", 409)

    @app.errorhandler(422)
    def handle_422(err):
        msg = getattr(err, "description", "Unprocessable entity / validation error.")
        return create_error_response(msg, "UNPROCESSABLE_ENTITY", 422)

    @app.errorhandler(500)
    def handle_500(err):
        return create_error_response(
            "An internal server error occurred.",
            "INTERNAL_SERVER_ERROR",
            500,
        )

    @app.errorhandler(Exception)
    def handle_unhandled_exception(err):
        if isinstance(err, HTTPException):
            return create_error_response(
                err.description,
                err.name.upper().replace(" ", "_"),
                err.code or 500,
            )
        # Never leak traceback or sensitive info in API responses
        app.logger.error(f"Unhandled exception: {str(err)}", exc_info=True)
        return create_error_response(
            "An internal server error occurred.",
            "INTERNAL_SERVER_ERROR",
            500,
        )
