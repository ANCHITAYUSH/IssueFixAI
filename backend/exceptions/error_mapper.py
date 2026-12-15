
import httpx
import requests

# SQLAlchemy database exception types.
from sqlalchemy.exc import (
    OperationalError,
    InterfaceError,
    IntegrityError,
    TimeoutError as DatabaseTimeoutError,
    SQLAlchemyError
)

from google.genai import errors

from exceptions.app_exception import AppException


def map_exception(error):
    """
    Convert technical exceptions into safe,
    user-friendly application exceptions.
    """

    # Track visited exceptions to avoid
    # circular exception-cause references.
    seen = set()

    while error is not None and id(error) not in seen:

        seen.add(id(error))

        # Preserve exceptions that are already
        # formatted using our application contract.
        if isinstance(error, AppException):

            return error

                
        # ======================================
        # POSTGRESQL DATABASE ERRORS
        # ======================================

        # Connection pool or database timeout.
        if isinstance(error, DatabaseTimeoutError):

            return AppException(

                504,

                "DATABASE_TIMEOUT",

                "Database request timed out",

                "The database did not respond "
                "within the expected time.",

                "Try again later.",

                True,

                10
            )


        # PostgreSQL connection failure.
        if isinstance(
            error,
            (OperationalError, InterfaceError)
        ):

            return AppException(

                503,

                "DATABASE_UNAVAILABLE",

                "Database temporarily unavailable",

                "The application could not complete "
                "a database operation.",

                "Check database connectivity "
                "and configuration.",

                True,

                10
            )


        # Database constraint violation.
        if isinstance(error, IntegrityError):

            return AppException(

                409,

                "DATABASE_CONFLICT",

                "Database conflict",

                "The operation conflicts with "
                "an existing database constraint."
            )


        # Other SQLAlchemy database errors.
        if isinstance(error, SQLAlchemyError):

            return AppException(

                500,

                "DATABASE_ERROR",

                "Database operation failed",

                "An unexpected database error occurred.",

                "Check server logs."
            )


        # ======================================
        # GEMINI API ERRORS
        # ======================================

        if isinstance(error, errors.APIError):

            code = error.code

            # Gemini quota or rate limit exceeded.
            if code == 429:

                return AppException(
                    429,
                    "LLM_RATE_LIMIT",
                    "AI usage limit reached",
                    "The AI provider quota or rate "
                    "limit has been reached.",
                    "Check quota before retrying.",
                    True
                )

            # Temporary Gemini server failure.
            if code in (500, 502, 503, 504):

                return AppException(
                    503,
                    "LLM_UNAVAILABLE",
                    "AI service temporarily unavailable",
                    "The AI provider is unavailable "
                    "or experiencing high demand.",
                    "Try again later.",
                    True,
                    30
                )

            # Invalid credentials or unavailable model.
            if code in (401, 403, 404):

                return AppException(
                    503,
                    "LLM_CONFIGURATION_ERROR",
                    "AI configuration error",
                    "The configured AI model or "
                    "credentials could not be used.",
                    "Check model and API credentials."
                )

            # Other Gemini request failures.
            return AppException(
                502,
                "LLM_REQUEST_FAILED",
                "AI request failed",
                "The AI provider rejected the request.",
                "Check server configuration and logs."
            )

        # ======================================
        # TIMEOUT ERRORS
        # ======================================

        if isinstance(
            error,
            (
                httpx.TimeoutException,
                requests.exceptions.Timeout,
                TimeoutError
            )
        ):

            return AppException(
                504,
                "REQUEST_TIMEOUT",
                "Request timed out",
                "An external service took too "
                "long to respond.",
                "Try again later.",
                True
            )

        # ======================================
        # NETWORK ERRORS
        # ======================================

        if isinstance(
            error,
            (
                httpx.TransportError,
                requests.exceptions.ConnectionError
            )
        ):

            return AppException(
                503,
                "NETWORK_ERROR",
                "Connection unavailable",
                "An external service could not "
                "be reached.",
                "Check connectivity and retry.",
                True
            )

        # ======================================
        # GITHUB HTTP ERRORS
        # ======================================

        if (
            isinstance(
                error,
                requests.exceptions.HTTPError
            )
            and error.response is not None
        ):

            status = error.response.status_code

            # Repository or issue does not exist.
            if status == 404:

                return AppException(
                    404,
                    "GITHUB_NOT_FOUND",
                    "GitHub resource not found",
                    "The requested GitHub resource "
                    "is unavailable."
                )

            # GitHub denied access or limited requests.
            if status in (403, 429):

                return AppException(
                    503,
                    "GITHUB_ACCESS_LIMIT",
                    "GitHub access limited",
                    "GitHub denied or limited access.",
                    "Check credentials and quota."
                )

            # Other GitHub request failures.
            return AppException(
                502,
                "GITHUB_REQUEST_FAILED",
                "GitHub request failed",
                "GitHub could not complete the request."
            )

        # Follow the original exception when another
        # exception has wrapped it using raise ... from.
        error = error.__cause__

    # ==========================================
    # UNKNOWN APPLICATION ERRORS
    # ==========================================

    # Never expose raw tracebacks, API keys,
    # local file paths or provider response bodies.
    return AppException(
        500,
        "INTERNAL_ERROR",
        "Something went wrong",
        "An unexpected error occurred.",
        "Check server logs or contact support."
    )
