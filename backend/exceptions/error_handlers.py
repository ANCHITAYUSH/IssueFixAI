
import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from exceptions.app_exception import AppException
from exceptions.error_mapper import map_exception


logger = logging.getLogger(__name__)


def error_response(error):
    """
    Convert an AppException into an HTTP response.
    """

    headers = {}

    # Include retry guidance when available.
    if error.retry_after is not None:

        headers["Retry-After"] = str(
            error.retry_after
        )

    # Return structured JSON with the correct
    # HTTP status code.
    return JSONResponse(
        content=error.to_dict(),
        status_code=error.status_code,
        headers=headers
    )


def register_exception_handlers(app):
    """
    Register global exception handlers
    for the FastAPI application.
    """

    # ==========================================
    # CUSTOM APPLICATION EXCEPTIONS
    # ==========================================

    @app.exception_handler(AppException)
    async def application_error(request, error):

        # Log only safe diagnostic information.
        logger.warning(
            "%s %s: %s",
            request.method,
            request.url.path,
            error.code
        )

        return error_response(error)

    # ==========================================
    # REQUEST VALIDATION ERRORS
    # ==========================================

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):

        # Create a standardized validation error.
        app_error = AppException(
            422,
            "VALIDATION_ERROR",
            "Invalid request",
            "Check the request fields."
        )

        payload = app_error.to_dict()

        # Include invalid field names without
        # exposing the original input values.
        payload["error"]["fields"] = [
            {
                "field": ".".join(
                    map(str, item["loc"])
                ),
                "type": item["type"]
            }
            for item in error.errors()
        ]

        return JSONResponse(
            content=payload,
            status_code=422
        )

    # ==========================================
    # STANDARD HTTP EXCEPTIONS
    # ==========================================

    @app.exception_handler(HTTPException)
    async def http_error(request, error):

        # Convert existing HTTP errors into
        # the standard application format.
        mapped = AppException(
            error.status_code,
            "HTTP_ERROR",
            "Request failed",
            "The request could not be completed."
        )

        # Preserve existing protocol headers.
        return JSONResponse(
            content=mapped.to_dict(),
            status_code=error.status_code,
            headers=error.headers
        )

    # ==========================================
    # UNEXPECTED EXCEPTIONS
    # ==========================================

    @app.exception_handler(Exception)
    async def unexpected_error(request, error):

        # Log the exception type without exposing
        # sensitive provider response information.
        logger.error(
            "Unhandled error: %s",
            type(error).__name__
        )

        # Translate the exception into our
        # standardized error response.
        return error_response(
            map_exception(error)
        )
