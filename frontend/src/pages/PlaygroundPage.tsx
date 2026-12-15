import { LoaderCircle } from "lucide-react";

import { motion } from "motion/react";

import { Hero } from "../features/playground/Hero";
import { MissionForm } from "../features/playground/MissionForm";
import { AISquad } from "../features/playground/AISquad";

import {
  MissionProgress,
  getActiveSquadMember,
} from "../features/investigation/MissionProgress";

import {
  LiveTerminal,
} from "../features/investigation/LiveTerminal";

import {
  AnalysisResult,
} from "../features/workbench/AnalysisResult";

import {
  ErrorAlert,
} from "../components/common/ErrorAlert";

import { Panel } from "../components/ui/Panel";

import {
  useAnalysisJob,
} from "../hooks/useAnalysisJob";

import {
  useBackendHealth,
} from "../hooks/useBackendHealth";

import type {
  MascotMood,
} from "../components/mascot/BugMascot";

export function PlaygroundPage() {
  // Centralized job state and backend communication.
  const analysis = useAnalysisJob();

  // Monitor backend availability.
  const health = useBackendHealth();

  // Determine the mascot's current expression.
  const mood: MascotMood =
    analysis.error || analysis.resultError
      ? "error"
      : analysis.isRunning ||
          analysis.isResultLoading
        ? "working"
        : analysis.result
          ? "success"
          : "idle";

  // Activate the appropriate squad member
  // using the real backend stage.
  const activeMember =
    analysis.isRunning
      ? getActiveSquadMember(
          analysis.job?.stage
        )
      : undefined;

  return (
    <div className="space-y-6">

      {/* Animated hero */}
      <Hero mood={mood} />

      {/* Backend connectivity warning */}
      {health.isError && (
        <Panel className="border-sunshine">
          <p className="text-sm font-bold text-sunshine">
            Backend connectivity issue detected.
          </p>

          <p className="mt-2 text-xs text-muted">
            Ensure FastAPI is running at
            http://127.0.0.1:8000.
            You can retry the health check
            from the navigation bar.
          </p>
        </Panel>
      )}

      {/* Mission submission */}
      <MissionForm
        onLaunch={(mission) => {
          void analysis.launch(mission);
        }}
        isRunning={
          analysis.isRunning ||
          analysis.isResultLoading
        }
      />

      {/* Interactive squad */}
      <AISquad
        activeMember={activeMember}
      />

      {/* Actual background job progress */}
      <MissionProgress
        job={analysis.job}
        connection={analysis.connection}
        isSubmitting={analysis.isSubmitting}
      />

      {/* Structured analysis errors */}
      {analysis.error && (
        <ErrorAlert
          error={analysis.error}
          onRetry={
            analysis.job?.status === "failed"
              ? analysis.retry
              : undefined
          }
          isRetrying={analysis.isRunning}
        />
      )}

      {/* Actual backend progress snapshots */}
      <LiveTerminal
        logs={analysis.logs}
        isRunning={analysis.isRunning}
      />

      {/* Loading final analysis results */}
      {analysis.isResultLoading && (
        <Panel>
          <div className="flex items-center gap-3">
            <LoaderCircle className="animate-spin text-lavender" />

            <p className="text-sm font-bold text-muted">
              Retrieving the completed analysis...
            </p>
          </div>
        </Panel>
      )}

      {/* Retry result retrieval without rerunning AI. */}
      {analysis.resultError && (
        <ErrorAlert
          error={analysis.resultError}
          onRetry={() => {
            void analysis.refetchResult();
          }}
        />
      )}

      {/* Display the completed analysis */}
      {analysis.result && analysis.job && (
        <motion.div
          initial={{
            opacity: 0,
            y: 12,
          }}
          animate={{
            opacity: 1,
            y: 0,
          }}
          transition={{
            duration: 0.4,
          }}
        >
          <AnalysisResult
            key={analysis.job.job_id}
            jobId={analysis.job.job_id}
            result={analysis.result}
          />
        </motion.div>
      )}
    </div>
  );
}