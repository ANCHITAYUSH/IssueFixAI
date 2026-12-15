// Represents our backend's structured error response.
export interface ApiErrorDetails {
  code: string;
  title: string;
  message: string;
  suggestion?: string;
  retryable: boolean;
  retry_after?: number | null;
}

// Standard error response from FastAPI.
export interface ApiErrorResponse {
  success: false;
  error: ApiErrorDetails;
}

// Custom JavaScript error containing HTTP status
// and structured backend error information.
export class ApiError extends Error {
  public readonly status: number;
  public readonly details: ApiErrorDetails;

  constructor(status: number, details: ApiErrorDetails) {
    super(details.message);

    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

// Convert unknown JavaScript errors into a
// consistent format that our UI can display.
export function normalizeError(
  error: unknown
): ApiErrorDetails {
  if (error instanceof ApiError) {
    return error.details;
  }

  return {
    code: "UNEXPECTED_ERROR",
    title: "Something went wrong",
    message:
      error instanceof Error
        ? error.message
        : "An unexpected error occurred.",
    suggestion: "Check the application and try again.",
    retryable: true,
  };
}