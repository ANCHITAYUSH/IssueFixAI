import type { ApiErrorDetails } from "./error.types";

// Possible states of a backend analysis job.
export type JobStatus =
  | "queued"
  | "running"
  | "completed"
  | "failed";

// Request sent to POST /api/v1/jobs.
export interface CreateJobRequest {
  issue_url: string;
  use_agent: boolean;
}

// Background job returned by FastAPI.
export interface AnalysisJob {
  job_id: string;
  issue_url: string;
  use_agent: boolean;

  status: JobStatus;

  progress: number;
  stage: string;
  message: string;

  created_at: string;
  updated_at: string;

  started_at?: string | null;
  completed_at?: string | null;

  error?: string | null;
  error_details?: ApiErrorDetails | null;
}

// Individual progress snapshot displayed
// in our investigation terminal.
export interface InvestigationLog {
  id: string;
  timestamp: string;
  stage: string;
  message: string;
  progress: number;
}

// State of our SSE connection.
export type ConnectionStatus =
  | "idle"
  | "connecting"
  | "connected"
  | "reconnecting"
  | "closed";

// Check whether a job has finished processing.
export function isTerminalJob(job: AnalysisJob): boolean {
  return (
    job.status === "completed" ||
    job.status === "failed"
  );
}