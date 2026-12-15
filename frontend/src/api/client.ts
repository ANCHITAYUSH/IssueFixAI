import {
  ApiError,
  type ApiErrorResponse,
} from "../types/error.types";

// Remove trailing slashes to avoid malformed URLs.
export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000"
).replace(/\/+$/, "");

// Construct a complete backend URL.
export function apiUrl(path: string): string {
  const normalizedPath = path.startsWith("/")
    ? path
    : `/${path}`;

  return `${API_BASE_URL}${normalizedPath}`;
}

// Convert unsuccessful HTTP responses into ApiError.
async function parseHttpError(
  response: Response
): Promise<ApiError> {
  let payload: ApiErrorResponse | null = null;

  try {
    payload = await response.json();
  } catch {
    // The response may not contain valid JSON.
  }

  if (
    payload?.error &&
    typeof payload.error.message === "string"
  ) {
    return new ApiError(
      response.status,
      payload.error
    );
  }

  // Fallback for non-standard backend responses.
  return new ApiError(response.status, {
    code: `HTTP_${response.status}`,
    title: "Request failed",
    message: `The server returned HTTP ${response.status}.`,
    suggestion: "Check the backend and try again.",
    retryable:
      response.status === 429 ||
      response.status >= 500,
  });
}

// Shared HTTP request implementation.
async function request(
  path: string,
  options: RequestInit = {},
  timeoutMs = 15_000
): Promise<Response> {
  // Combine a request timeout with any caller-provided
  // cancellation signal.
  const timeoutSignal = AbortSignal.timeout(timeoutMs);

  const signal = options.signal
    ? AbortSignal.any([
        options.signal,
        timeoutSignal,
      ])
    : timeoutSignal;

  const headers = new Headers(options.headers);

  headers.set("Accept", "application/json");

  // Set Content-Type only when sending a request body.
  if (options.body && !headers.has("Content-Type")) {
    headers.set(
      "Content-Type",
      "application/json"
    );
  }

  try {
    const response = await fetch(apiUrl(path), {
      ...options,
      headers,
      signal,
    });

    if (!response.ok) {
      throw await parseHttpError(response);
    }

    return response;
  } catch (error) {
    // Preserve structured backend errors.
    if (error instanceof ApiError) {
      throw error;
    }

    // Preserve cancellation requested by the caller.
    if (options.signal?.aborted) {
      throw error;
    }

    if (timeoutSignal.aborted) {
      throw new ApiError(504, {
        code: "REQUEST_TIMEOUT",
        title: "Request timed out",
        message: "The backend did not respond in time.",
        suggestion:
          "Check the job history before submitting again.",
        retryable: true,
      });
    }

    // Handle network failures and inaccessible backend.
    throw new ApiError(0, {
      code: "NETWORK_ERROR",
      title: "Backend unreachable",
      message:
        "Unable to connect to the Bug Hunter API.",
      suggestion:
        "Ensure FastAPI is running on port 8000 and CORS is configured.",
      retryable: true,
    });
  }
}

// Generic JSON request.
export async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await request(path, options);

  return (await response.json()) as T;
}

// Download a file from the backend.
export async function apiDownload(
  path: string
): Promise<Blob> {
  const response = await request(path, {
    headers: {
      Accept: "text/plain",
    },
  });

  return response.blob();
}