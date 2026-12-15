
class AppException(Exception):
    """
    Standard application exception shared by
    FastAPI endpoints and background jobs.
    """

    def __init__(
        self,
        status_code,
        code,
        title,
        message,
        suggestion="",
        retryable=False,
        retry_after=None
    ):

        # Initialize Python's built-in Exception.
        super().__init__(message)

        # HTTP status code associated with the error.
        self.status_code = status_code

        # Store structured error information.
        self.details = {
            "code": code,
            "title": title,
            "message": message,
            "suggestion": suggestion,
            "retryable": retryable,
            "retry_after": retry_after
        }

        # Provide convenient access to common fields.
        self.code = code
        self.title = title
        self.message = message
        self.retryable = retryable
        self.retry_after = retry_after

    def to_dict(self):
        """
        Convert the exception into a JSON-compatible
        response that can be consumed by React.
        """

        return {
            "success": False,
            "error": self.details.copy()
        }
