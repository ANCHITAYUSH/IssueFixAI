import { motion } from "motion/react";

import {
  ArrowRight,
  Brain,
  Zap,
  Clock,
  GitFork,
} from "lucide-react";

import { Panel } from "../../components/ui/Panel";
import { Button } from "../../components/ui/Button";

import { cn } from "../../lib/utils";

import type {
  AnalysisJob,
  JobStatus,
} from "../../types/job.types";

interface HuntCardProps {
  job: AnalysisJob;
  onSelect: (jobId: string) => void;
}

// Visual styling for each job status.
const statusStyles: Record<
  JobStatus,
  { text: string; background: string }
> = {
  completed: {
    text: "text-lime",
    background: "bg-lime",
  },

  failed: {
    text: "text-bubblegum",
    background: "bg-bubblegum",
  },

  running: {
    text: "text-lavender",
    background: "bg-lavender",
  },

  queued: {
    text: "text-sunshine",
    background: "bg-sunshine",
  },
};

// Extract repository and issue number from the URL.
function parseIssueUrl(issueUrl: string) {
  try {
    const url = new URL(issueUrl);

    const parts = url.pathname
      .split("/")
      .filter(Boolean);

    return {
      repository: `${parts[0]}/${parts[1]}`,
      issueNumber: parts[3] ?? "Unknown",
    };
  } catch {
    return {
      repository: issueUrl,
      issueNumber: "Unknown",
    };
  }
}

export function HuntCard({
  job,
  onSelect,
}: HuntCardProps) {

  const { repository, issueNumber } =
    parseIssueUrl(job.issue_url);

  const style = statusStyles[job.status];

  const progress = Math.max(
    0,
    Math.min(100, job.progress)
  );

  return (
    <motion.div
      whileHover={{ y: -4 }}
      transition={{
        type: "spring",
        stiffness: 300,
        damping: 22,
      }}
    >

      <Panel className="h-full space-y-4 hover:border-lavender">

        {/* Repository and job status */}
        <div className="flex items-start justify-between gap-3">

          <div className="flex min-w-0 items-center gap-2">

            <GitFork
              size={17}
              className="shrink-0 text-lavender"
            />

            <span className="break-all font-code text-xs text-muted">
              {repository}
            </span>

          </div>

          <span
            className={cn(
              "shrink-0 text-[10px] font-black",
              style.text
            )}
          >
            ● {job.status.toUpperCase()}
          </span>

        </div>

        {/* Issue number */}
        <h2 className="font-heading text-3xl font-black">
          Issue #{issueNumber}
        </h2>

        {/* Hunt mode */}
        <div className="flex flex-wrap items-center gap-2 text-xs font-bold">

          {job.use_agent ? (
            <Brain
              size={16}
              className="text-lavender"
            />
          ) : (
            <Zap
              size={16}
              className="text-sunshine"
            />
          )}

          {job.use_agent
            ? "Deep hunt"
            : "Quick scan"}

        </div>

        {/* Job creation date */}
        <div className="flex items-center gap-2 text-xs text-muted">

          <Clock size={14} />

          {new Date(
            job.created_at
          ).toLocaleString()}

        </div>

        {/* Real backend progress */}
        <div className="space-y-2">

          <div className="flex justify-between text-xs text-muted">

            <span>{job.stage}</span>

            <span>{progress}%</span>

          </div>

          <div
            role="progressbar"
            aria-label="Hunt progress"
            aria-valuenow={progress}
            aria-valuemin={0}
            aria-valuemax={100}
            className="h-2 overflow-hidden rounded-full bg-elevated"
          >

            <motion.div
              initial={{ width: 0 }}
              animate={{
                width: `${progress}%`,
              }}
              className={cn(
                "h-full rounded-full",
                style.background
              )}
            />

          </div>

        </div>

        {/* Latest backend message */}
        <p className="min-h-10 break-words text-xs leading-relaxed text-muted">
          {job.message}
        </p>

        {/* Open the stored investigation */}
        <Button
          variant="secondary"
          className="w-full justify-between"
          onClick={() => onSelect(job.job_id)}
        >
          View hunt

          <ArrowRight size={16} />
        </Button>

      </Panel>

    </motion.div>
  );
}