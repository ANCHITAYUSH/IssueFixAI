import { useQuery } from "@tanstack/react-query";

import {
  ArrowLeft,
  LoaderCircle,
} from "lucide-react";

import {
  getJob,
  getJobResult,
} from "../../api/jobs.api";

import {
  isTerminalJob,
} from "../../types/job.types";

import {
  normalizeError,
} from "../../types/error.types";

import {
  AnalysisResult,
} from "../workbench/AnalysisResult";

import {
  MissionProgress,
} from "../investigation/MissionProgress";

import {
  ErrorAlert,
} from "../../components/common/ErrorAlert";

import { Panel } from "../../components/ui/Panel";
import { Button } from "../../components/ui/Button";

interface HuntDetailsProps {
  jobId: string;
  onBack: () => void;
}

export function HuntDetails({
  jobId,
  onBack,
}: HuntDetailsProps) {

  // Fetch the current state of the selected job.
  const jobQuery = useQuery({

    queryKey: ["hunt-details", jobId],

    queryFn: ({ signal }) =>
      getJob(jobId, signal),

    // Continue polling while the job is active.
    refetchInterval: (query) => {

      const job = query.state.data;

      if (job && isTerminalJob(job)) {
        return false;
      }

      return 3000;
    },

    retry: 1,
  });

  const job = jobQuery.data;

  // Retrieve the stored result only after completion.
  const resultQuery = useQuery({

    queryKey: ["analysis-result", jobId],

    queryFn: ({ signal }) =>
      getJobResult(jobId, signal),

    enabled: job?.status === "completed",

    staleTime: Infinity,

    retry: 1,
  });

  return (
    <div className="space-y-5">

      {/* Back navigation */}
      <Button
        variant="secondary"
        onClick={onBack}
      >
        <ArrowLeft size={18} />

        Back to history
      </Button>

      {/* Loading job information */}
      {jobQuery.isPending && (
        <Panel>

          <div className="flex items-center gap-3">

            <LoaderCircle className="animate-spin text-lavender" />

            Loading investigation...

          </div>

        </Panel>
      )}

      {/* Job retrieval error */}
      {jobQuery.isError && (
        <ErrorAlert
          error={normalizeError(jobQuery.error)}
          onRetry={() => {
            void jobQuery.refetch();
          }}
        />
      )}

      {/* Investigation details */}
      {job && (
        <>

          <Panel>

            <h2 className="font-heading text-2xl font-black text-lavender">
              Investigation details
            </h2>

            <a
              href={job.issue_url}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-3 block break-all text-sm text-muted hover:text-lavender"
            >
              {job.issue_url}
            </a>

            <p className="mt-3 font-code text-xs text-muted">
              JOB ID: {job.job_id}
            </p>

          </Panel>

          {/* Reuse the existing progress component */}
          <MissionProgress
            job={job}
            connection="idle"
            isSubmitting={false}
          />

          {/* History uses polling rather than SSE. */}
          {!isTerminalJob(job) && (
            <p className="text-xs text-muted">
              Refreshing investigation status
              every 3 seconds.
            </p>
          )}

          {/* Display the original stored failure */}
          {job.status === "failed" && (
            <ErrorAlert
              error={
                job.error_details ?? {
                  code: "ANALYSIS_FAILED",
                  title: "Investigation failed",
                  message:
                    job.error ??
                    "The investigation could not finish.",
                  retryable: false,
                }
              }
            />
          )}

          {/* Loading the completed result */}
          {job.status === "completed" &&
            resultQuery.isPending && (

              <Panel>

                <div className="flex items-center gap-3">

                  <LoaderCircle className="animate-spin text-lavender" />

                  Loading saved analysis...

                </div>

              </Panel>

            )}

          {/* Error retrieving stored results */}
          {resultQuery.isError && (
            <ErrorAlert
              error={normalizeError(
                resultQuery.error
              )}
              onRetry={() => {
                void resultQuery.refetch();
              }}
            />
          )}

          {/* Reuse the complete Day 10 workbench */}
          {resultQuery.data && (
            <AnalysisResult
              key={jobId}
              jobId={jobId}
              result={resultQuery.data}
            />
          )}

        </>
      )}

    </div>
  );
}