import {
  AlertTriangle,
  RefreshCw,
} from "lucide-react";

import { Panel } from "../ui/Panel";
import { Button } from "../ui/Button";

import type {
  ApiErrorDetails,
} from "../../types/error.types";

interface ErrorAlertProps {
  error: ApiErrorDetails;
  onRetry?: () => void;
  isRetrying?: boolean;
}

export function ErrorAlert({
  error,
  onRetry,
  isRetrying = false,
}: ErrorAlertProps) {
  return (
    <Panel
      role="alert"
      className="border-bubblegum"
    >
      <div className="flex items-start gap-4">

        {/* Error icon */}
        <div className="shrink-0 rounded-lg bg-bubblegum p-3 text-ink">
          <AlertTriangle size={24} />
        </div>

        <div className="min-w-0 flex-1">

          {/* Human-readable error title */}
          <h2 className="font-heading text-xl font-black text-bubblegum">
            {error.title}
          </h2>

          {/* Machine-readable error code */}
          <p className="mt-1 break-all font-code text-xs text-muted">
            {error.code}
          </p>

          {/* Detailed message */}
          <p className="mt-3 text-sm leading-relaxed text-foreground">
            {error.message}
          </p>

          {/* Suggested recovery steps */}
          {error.suggestion && (
            <p className="mt-3 text-sm leading-relaxed text-muted">
              {error.suggestion}
            </p>
          )}

          {/* Backend retry recommendation */}
          {typeof error.retry_after === "number" &&
            error.retry_after > 0 && (
              <p className="mt-3 text-xs font-bold text-sunshine">
                Recommended wait:{" "}
                {error.retry_after} seconds.
              </p>
            )}

          {/* Retry only when appropriate. */}
          {error.retryable && onRetry && (
            <Button
              variant="danger"
              className="mt-5"
              disabled={isRetrying}
              onClick={onRetry}
            >
              <RefreshCw
                size={16}
                className={
                  isRetrying
                    ? "animate-spin"
                    : ""
                }
              />

              {isRetrying
                ? "Retrying..."
                : "Retry"}
            </Button>
          )}
        </div>
      </div>
    </Panel>
  );
}