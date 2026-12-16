import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import {
  createJob,
  getJob,
  getJobResult,
  getJobEventsUrl,
} from "../api/jobs.api";

import {
  isTerminalJob,
  type AnalysisJob,
  type ConnectionStatus,
  type InvestigationLog,
} from "../types/job.types";

import {
  normalizeError,
  type ApiErrorDetails,
} from "../types/error.types";

import type {
  MissionInput,
} from "../types/playground";

// Limit terminal history to avoid unbounded memory growth.
const MAX_LOGS = 100;

// Basic runtime validation for incoming job snapshots.
function isJobSnapshot(
  value: unknown
): value is AnalysisJob {
  if (!value || typeof value !== "object") {
    return false;
  }

  const job = value as Partial<AnalysisJob>;

  return (
    typeof job.job_id === "string" &&
    typeof job.progress === "number" &&
    Number.isFinite(job.progress) &&
    typeof job.stage === "string" &&
    typeof job.message === "string" &&
    typeof job.updated_at === "string" &&
    (
      job.status === "queued" ||
      job.status === "running" ||
      job.status === "completed" ||
      job.status === "failed"
    )
  );
}

export function useAnalysisJob() {

  const queryClient = useQueryClient();
  
  const [job, setJob] =
    useState<AnalysisJob | null>(null);

  const [logs, setLogs] =
    useState<InvestigationLog[]>([]);

  const [connection, setConnection] =
    useState<ConnectionStatus>("idle");

  const [error, setError] =
    useState<ApiErrorDetails | null>(null);

  const [lastMission, setLastMission] =
    useState<MissionInput | null>(null);

  // Store current job information for asynchronous callbacks.
  const jobRef = useRef<AnalysisJob | null>(null);

  // Prevent multiple simultaneous job submissions.
  const submittingRef = useRef(false);

  // Store the current EventSource connection.
  const eventSourceRef =
    useRef<EventSource | null>(null);

  // Close any existing SSE connection.
  const closeStream = useCallback(() => {
    eventSourceRef.current?.close();
    eventSourceRef.current = null;
  }, []);

  // Accept a new job snapshot from SSE or polling.
  const applySnapshot = useCallback(
    (snapshot: AnalysisJob) => {
      const previous = jobRef.current;

      // Ignore updates belonging to an old job.
      if (
        previous &&
        previous.job_id !== snapshot.job_id
      ) {
        return;
      }

      // Ignore delayed updates after a terminal state.
      if (
        previous &&
        isTerminalJob(previous)
      ) {
        return;
      }

      // Ignore older snapshots.
      if (
        previous &&
        Date.parse(snapshot.updated_at) <
          Date.parse(previous.updated_at)
      ) {
        return;
      }

      // Progress should not move backwards.
      if (
        previous &&
        snapshot.progress < previous.progress
      ) {
        return;
      }

      jobRef.current = snapshot;
      setJob(snapshot);

      // Record only meaningful progress changes.
      setLogs((currentLogs) => {
        const last =
          currentLogs[currentLogs.length - 1];

        if (
          last?.stage === snapshot.stage &&
          last?.message === snapshot.message &&
          last?.progress === snapshot.progress
        ) {
          return currentLogs;
        }

        const entry: InvestigationLog = {
          id: [
            snapshot.job_id,
            snapshot.updated_at,
            snapshot.stage,
            snapshot.progress,
          ].join("-"),

          timestamp: snapshot.updated_at,
          stage: snapshot.stage,
          message: snapshot.message,
          progress: snapshot.progress,
        };

        return [
          ...currentLogs,
          entry,
        ].slice(-MAX_LOGS);
      });

      // Handle terminal job states.
      if (snapshot.status === "failed") {
        setError(
          snapshot.error_details ?? {
            code: "ANALYSIS_FAILED",
            title: "Bug hunt failed",
            message:
              snapshot.error ||
              "The backend could not complete the analysis.",
            suggestion:
              "Check the backend logs before retrying.",
            retryable: true,
          }
        );
      }

      if (isTerminalJob(snapshot)) {
        closeStream();
        setConnection("closed");
        // Refresh history when a job finishes or fails.
        void queryClient.invalidateQueries({
          queryKey: ["hunt-history"],
        });
      }
    },
    [closeStream, queryClient]
  );

  const createMutation = useMutation({

    mutationFn: createJob,

    retry: false,

    // Refresh cached history after a job is created.
    onSuccess: () => {

      void queryClient.invalidateQueries({
        queryKey: ["hunt-history"],
      });

    },
  });

  // Launch a new mission.
  async function launch(mission: MissionInput) {
    if (submittingRef.current) {
      return;
    }

    if (
      jobRef.current &&
      !isTerminalJob(jobRef.current)
    ) {
      return;
    }

    submittingRef.current = true;

    // Clear the previous investigation.
    closeStream();

    jobRef.current = null;

    setJob(null);
    setLogs([]);
    setError(null);
    setLastMission(mission);
    setConnection("idle");

    try {
      const createdJob =
        await createMutation.mutateAsync({
          issue_url: mission.issueUrl,

          // Map frontend modes to the backend contract.
          use_agent: mission.mode === "deep",
        });

      if (!isJobSnapshot(createdJob)) {
        throw new Error(
          "The backend returned an invalid job response."
        );
      }

      applySnapshot(createdJob);
    } catch (requestError) {
      setError(normalizeError(requestError));
    } finally {
      submittingRef.current = false;
    }
  }

  const jobId = job?.job_id;

  const isActiveJob =
    job !== null && !isTerminalJob(job);

  // Establish an SSE connection whenever
  // a new active job becomes available.
  useEffect(() => {
    if (!jobId || !isActiveJob) {
      return;
    }

    let disposed = false;

    const stream = new EventSource(
      getJobEventsUrl(jobId)
    );

    eventSourceRef.current = stream;

    stream.onopen = () => {
      if (!disposed) {
        setConnection("connected");
      }
    };

    // Process backend progress and completion events.
    function handleSnapshot(event: MessageEvent) {
      if (disposed) {
        return;
      }

      try {
        const data: unknown = JSON.parse(event.data);

        if (
          isJobSnapshot(data) &&
          data.job_id === jobId
        ) {
          applySnapshot(data);
        } else {
          setConnection("reconnecting");
        }
      } catch {
        // Polling will recover the latest job status.
        setConnection("reconnecting");
      }
    }

    stream.addEventListener(
      "progress",
      handleSnapshot
    );

    stream.addEventListener(
      "finished",
      handleSnapshot
    );

    // The backend may emit a job_error event when
    // the requested job is no longer available.
    stream.addEventListener("job_error", () => {
      if (!disposed) {
        stream.close();
        setConnection("reconnecting");
      }
    });

    // EventSource reconnects automatically after
    // temporary connection failures.
    stream.onerror = () => {
      if (
        !disposed &&
        jobRef.current &&
        !isTerminalJob(jobRef.current)
      ) {
        setConnection("reconnecting");
      }
    };

    // Clean up when the component unmounts
    // or the active job changes.
    return () => {
      disposed = true;

      stream.close();

      if (eventSourceRef.current === stream) {
        eventSourceRef.current = null;
      }
    };
  }, [
    jobId,
    isActiveJob,
    applySnapshot,
  ]);

  // Poll periodically as a safety net.
  // Poll faster when SSE is disconnected.
  useEffect(() => {
    if (!jobId || !isActiveJob) {
      return;
    }

    let disposed = false;
    let timeoutId: number | undefined;

    const controller = new AbortController();

    const delay =
      connection === "connected"
        ? 15_000
        : 3_000;

    async function poll() {
      try {
        const snapshot = await getJob(
          jobId!,
          controller.signal
        );

        if (
          !disposed &&
          isJobSnapshot(snapshot)
        ) {
          applySnapshot(snapshot);
        }
      } catch (pollError) {
        if (!disposed) {
          const details = normalizeError(pollError);

          // A missing job cannot be recovered through polling.
          if (
            details.code === "JOB_NOT_FOUND" ||
            details.code === "HTTP_404"
          ) {
            const current = jobRef.current;

            if (current) {
              applySnapshot({
                ...current,
                status: "failed",
                stage: "failed",
                message: "Job is no longer available.",
                updated_at: new Date().toISOString(),
                error_details: details,
              });
            }
          } else {
            setConnection("reconnecting");
          }
        }
      } finally {
        // Schedule another request only if the job
        // remains active.
        if (
          !disposed &&
          jobRef.current &&
          !isTerminalJob(jobRef.current)
        ) {
          timeoutId = window.setTimeout(
            poll,
            delay
          );
        }
      }
    }

    timeoutId = window.setTimeout(poll, delay);

    return () => {
      disposed = true;

      controller.abort();

      if (timeoutId !== undefined) {
        window.clearTimeout(timeoutId);
      }
    };
  }, [
    jobId,
    isActiveJob,
    connection,
    applySnapshot,
  ]);

  // Fetch the result only after successful completion.
  const resultQuery = useQuery({
    queryKey: ["analysis-result", jobId],

    queryFn: ({ signal }) =>
      getJobResult(jobId!, signal),

    enabled:
      Boolean(jobId) &&
      job?.status === "completed",

    retry: 1,

    // Completed results do not normally change.
    staleTime: Infinity,
  });

  // Retry the previous mission.
  // This creates a NEW backend job.
  function retry() {
    if (lastMission) {
      void launch(lastMission);
    }
  }

  return {
    job,
    logs,

    connection:
      isActiveJob && connection === "idle"
        ? "connecting" as const
        : connection,

    error,

    result: resultQuery.data ?? null,

    resultError: resultQuery.error
      ? normalizeError(resultQuery.error)
      : null,

    isResultLoading:
      job?.status === "completed" &&
      resultQuery.isPending,

    isRunning:
      createMutation.isPending ||
      isActiveJob,

    isSubmitting: createMutation.isPending,

    launch,
    retry,

    refetchResult: resultQuery.refetch,
  };
}