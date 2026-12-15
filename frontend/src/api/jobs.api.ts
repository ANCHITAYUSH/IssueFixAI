import {
  apiRequest,
  apiDownload,
  apiUrl,
} from "./client";

import type {
  AnalysisJob,
  CreateJobRequest,
} from "../types/job.types";

import type {
  AnalysisResult,
} from "../types/analysis.types";

const JOBS_PATH = "/api/v1/jobs";

// Create a background analysis job.
export function createJob(
  payload: CreateJobRequest
): Promise<AnalysisJob> {
  return apiRequest<AnalysisJob>(JOBS_PATH, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// Fetch the latest state of an existing job.
export function getJob(
  jobId: string,
  signal?: AbortSignal
): Promise<AnalysisJob> {
  return apiRequest<AnalysisJob>(
    `${JOBS_PATH}/${encodeURIComponent(jobId)}`,
    {
      method: "GET",
      signal,
    }
  );
}

// Fetch the final result of a completed analysis.
export function getJobResult(
  jobId: string,
  signal?: AbortSignal
): Promise<AnalysisResult> {
  return apiRequest<AnalysisResult>(
    `${JOBS_PATH}/${encodeURIComponent(jobId)}/result`,
    {
      method: "GET",
      signal,
    }
  );
}

// Create the SSE endpoint URL.
export function getJobEventsUrl(
  jobId: string
): string {
  return apiUrl(
    `${JOBS_PATH}/${encodeURIComponent(jobId)}/events`
  );
}

// Download the generated Git patch.
export async function downloadJobPatch(
  jobId: string
): Promise<void> {
  const blob = await apiDownload(
    `${JOBS_PATH}/${encodeURIComponent(jobId)}/patch`
  );

  // Create a temporary browser URL for the file.
  const objectUrl = URL.createObjectURL(blob);

  const anchor = document.createElement("a");

  anchor.href = objectUrl;
  anchor.download = `bughunter-${jobId}.patch`;

  document.body.appendChild(anchor);

  // Trigger the browser download.
  anchor.click();

  anchor.remove();

  // Release the temporary URL after the download starts.
  window.setTimeout(() => {
    URL.revokeObjectURL(objectUrl);
  }, 1000);
}