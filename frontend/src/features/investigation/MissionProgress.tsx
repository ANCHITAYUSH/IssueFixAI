import { motion } from "motion/react";

import {
  CheckCircle2,
  LoaderCircle,
  Radio,
  AlertCircle,
} from "lucide-react";

import { Panel } from "../../components/ui/Panel";
import { cn } from "../../lib/utils";

import type {
  AnalysisJob,
  ConnectionStatus,
} from "../../types/job.types";

// Translate backend stages into frontend characters.
export function getActiveSquadMember(
  stage?: string
): string | undefined {
  switch (stage) {
    case "validating":
    case "fetching":
    case "exploring":
      return "scout";

    case "indexing":
    case "retrieving":
    case "reading_files":
      return "brainy";

    case "investigating":
      return "detective";

    case "generating":
    case "patching":
      return "fixer";

    default:
      return undefined;
  }
}

interface MissionProgressProps {
  job: AnalysisJob | null;
  connection: ConnectionStatus;
  isSubmitting: boolean;
}

export function MissionProgress({
  job,
  connection,
  isSubmitting,
}: MissionProgressProps) {
  // Clamp progress to the valid percentage range.
  const progress = Math.min(
    100,
    Math.max(0, job?.progress ?? 0)
  );

  const isCompleted =
    job?.status === "completed";

  const isFailed =
    job?.status === "failed";

  const isWorking =
    isSubmitting ||
    job?.status === "queued" ||
    job?.status === "running";

  const message = isSubmitting
    ? "Submitting your mission..."
    : job?.message ?? "Ready to hunt.";

  return (
    <Panel className="mt-8">

      {/* Header and status */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 font-heading text-lg font-bold">

          {isCompleted ? (
            <CheckCircle2 className="text-lime" />
          ) : isFailed ? (
            <AlertCircle className="text-bubblegum" />
          ) : isWorking ? (
            <LoaderCircle className="animate-spin text-lavender" />
          ) : (
            <Radio className="text-lavender" />
          )}

          Mission progress
        </h2>

        <span
          className={cn(
            "font-code text-xl font-black",

            isCompleted
              ? "text-lime"
              : isFailed
                ? "text-bubblegum"
                : "text-lavender"
          )}
        >
          {progress}%
        </span>
      </div>

      {/* Animated progress bar */}
      <div
        role="progressbar"
        aria-label="Analysis progress"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={progress}
        className="mt-5 h-4 overflow-hidden rounded-full bg-elevated"
      >
        <motion.div
          initial={{ width: 0 }}
          animate={{
            width: `${progress}%`,
          }}
          transition={{
            duration: 0.5,
            ease: "easeOut",
          }}
          className={cn(
            "h-full rounded-full",

            isCompleted
              ? "bg-lime"
              : isFailed
                ? "bg-bubblegum"
                : "bg-lavender"
          )}
        />
      </div>

      {/* Actual backend message */}
      <p
        role="status"
        className="mt-4 text-sm font-bold text-foreground"
      >
        {message}
      </p>

      {/* Job metadata */}
      {job && (
        <div className="mt-4 flex flex-wrap gap-3 text-xs font-bold text-muted">

          <span>
            JOB: {job.job_id.slice(0, 8)}
          </span>

          <span>
            STATUS: {job.status.toUpperCase()}
          </span>

          <span>
            STAGE: {job.stage.toUpperCase()}
          </span>
        </div>
      )}

      {/* SSE connectivity */}
      {isWorking && (
        <div className="mt-4 flex items-center gap-2 text-xs">

          <span
            className={cn(
              "h-2 w-2 rounded-full",

              connection === "connected"
                ? "animate-pulse bg-lime"
                : "bg-sunshine"
            )}
          />

          <span className="text-muted">
            {connection === "connected"
              ? "Live connection established"
              : connection === "reconnecting"
                ? "Live connection interrupted — checking job status"
                : "Connecting to live updates..."}
          </span>
        </div>
      )}
    </Panel>
  );
}