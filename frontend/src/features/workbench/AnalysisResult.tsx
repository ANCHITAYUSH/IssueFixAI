import { useState } from "react";

import {
  Download,
  FileCode,
  CheckCircle2,
  AlertTriangle,
  Brain,
  Clock,
} from "lucide-react";

import { toast } from "sonner";

import { Panel } from "../../components/ui/Panel";
import { Button } from "../../components/ui/Button";

import {
  downloadJobPatch,
} from "../../api/jobs.api";

import {
  normalizeError,
} from "../../types/error.types";

import type {
  AnalysisResult as AnalysisResultType,
} from "../../types/analysis.types";

interface AnalysisResultProps {
  jobId: string;
  result: AnalysisResultType;
}

type ResultTab =
  | "patch"
  | "files"
  | "tests"
  | "agent";

// Display missing metrics without inventing values.
function formatMetric(
  value?: number,
  suffix = ""
): string {
  if (
    typeof value !== "number" ||
    !Number.isFinite(value)
  ) {
    return "—";
  }

  return `${value.toLocaleString(
    undefined,
    {
      maximumFractionDigits: 2,
    }
  )}${suffix}`;
}

export function AnalysisResult({
  jobId,
  result,
}: AnalysisResultProps) {
  const [tab, setTab] =
    useState<ResultTab>("patch");

  const [isDownloading, setIsDownloading] =
    useState(false);

  const hasPatch =
    result.patch.trim().length > 0;

  const isProposed =
    result.fix.status === "proposed";

  const metrics = [
    {
      label: "Files indexed",
      value: formatMetric(
        result.metrics.indexed_files
      ),
      color: "text-bubblegum",
      icon: FileCode,
    },
    {
      label: "Code chunks",
      value: formatMetric(
        result.metrics.indexed_chunks
      ),
      color: "text-sunshine",
      icon: Brain,
    },
    {
      label: "Agent tool calls",
      value: formatMetric(
        result.metrics.agent_tool_calls ??
          result.agent.tool_calls
      ),
      color: "text-lavender",
      icon: Brain,
    },
    {
      label: "Analysis time",
      value: formatMetric(
        result.metrics.analysis_latency,
        "s"
      ),
      color: "text-lime",
      icon: Clock,
    },
  ];

  async function handleDownload() {
    setIsDownloading(true);

    try {
      await downloadJobPatch(jobId);

      toast.success("Patch download started.");
    } catch (error) {
      toast.error(
        normalizeError(error).message
      );
    } finally {
      setIsDownloading(false);
    }
  }

  async function copyPatch() {
    try {
      await navigator.clipboard.writeText(
        result.patch
      );

      toast.success("Patch copied.");
    } catch {
      toast.error("Unable to copy the patch.");
    }
  }

  return (
    <section className="space-y-5">

      {/* Result heading */}
      <Panel className="border-lime">
        <div className="flex flex-wrap items-start justify-between gap-4">

          <div>
            <h2 className="flex items-center gap-3 font-heading text-2xl font-black text-lime">
              <CheckCircle2 />

              {isProposed
                ? "Proposed fix ready!"
                : "Investigation complete!"}
            </h2>

            <p className="mt-3 break-all text-sm text-muted">
              {result.repository} / Issue #
              {result.issue_number}
            </p>

            <p className="mt-2 font-code text-xs text-muted">
              COMMIT:{" "}
              {result.commit_sha.slice(0, 12)}
            </p>
          </div>

          {hasPatch && (
            <Button
              variant="success"
              disabled={isDownloading}
              onClick={() => {
                void handleDownload();
              }}
            >
              <Download size={18} />

              {isDownloading
                ? "Downloading..."
                : "Get patch"}
            </Button>
          )}
        </div>

        {/* Do not claim that generated fixes are verified. */}
        {!result.fix_verified && (
          <div className="mt-5 flex items-start gap-2 rounded-lg border border-sunshine/40 bg-canvas p-3">
            <AlertTriangle
              size={18}
              className="shrink-0 text-sunshine"
            />

            <p className="text-xs leading-relaxed text-sunshine">
              This analysis is not a verified fix.
              {!result.functional_tests_executed &&
                " Functional tests have not been executed."}
            </p>
          </div>
        )}
      </Panel>

      {/* Actual backend metrics */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {metrics.map((metric) => {
          const Icon = metric.icon;

          return (
            <Panel key={metric.label}>
              <Icon
                size={20}
                className={metric.color}
              />

              <p className="mt-3 text-xs font-bold text-muted">
                {metric.label}
              </p>

              <p
                className={
                  `mt-2 font-heading text-3xl ` +
                  `font-black ${metric.color}`
                }
              >
                {metric.value}
              </p>
            </Panel>
          );
        })}
      </div>

      {/* Issue summary and root cause */}
      <Panel>
        <h3 className="font-heading text-xl font-black text-lavender">
          Issue summary
        </h3>

        <p className="mt-3 whitespace-pre-wrap text-sm leading-relaxed text-muted">
          {result.fix.issue_summary}
        </p>

        <h3 className="mt-6 font-heading text-xl font-black text-lavender">
          Identified root cause
        </h3>

        <p className="mt-3 whitespace-pre-wrap text-sm leading-relaxed text-foreground">
          {result.fix.root_cause}
        </p>
      </Panel>

      {/* Result workbench */}
      <Panel>

        {/* Tab selection */}
        <div className="flex flex-wrap gap-2">
          {(
            [
              ["patch", "Code patch"],
              ["files", "Source files"],
              ["tests", "Suggested tests"],
              ["agent", "Agent activity"],
            ] as const
          ).map(([id, label]) => (
            <Button
              key={id}
              variant={
                tab === id
                  ? "primary"
                  : "secondary"
              }
              aria-pressed={tab === id}
              className="px-3 py-2 text-xs"
              onClick={() => setTab(id)}
            >
              {label}
            </Button>
          ))}
        </div>

        {/* Generated Git patch */}
        {tab === "patch" && (
          <div className="mt-5">

            {hasPatch ? (
              <>
                <div className="mb-3 flex items-center justify-between gap-3">
                  <span className="text-xs font-bold text-muted">
                    GENERATED UNIFIED DIFF
                  </span>

                  <Button
                    variant="secondary"
                    className="px-3 py-2 text-xs"
                    onClick={() => {
                      void copyPatch();
                    }}
                  >
                    Copy patch
                  </Button>
                </div>

                <pre className="max-h-[500px] overflow-auto rounded-lg border border-outline bg-canvas p-3 text-xs leading-loose">

                  {result.patch
                    .split("\n")
                    .map((line, index) => {
                      const isAddition =
                        line.startsWith("+") &&
                        !line.startsWith("+++ ");

                      const isDeletion =
                        line.startsWith("-") &&
                        !line.startsWith("--- ");

                      return (
                        <span
                          key={index}
                          className={
                            "block " +
                            (
                              isAddition
                                ? "bg-[#203c27] text-lime"
                                : isDeletion
                                  ? "bg-[#48212f] text-bubblegum"
                                  : "text-muted"
                            )
                          }
                        >
                          {line || " "}
                        </span>
                      );
                    })}
                </pre>
              </>
            ) : (
              <p className="text-sm text-muted">
                No patch was generated for this analysis.
              </p>
            )}
          </div>
        )}

        {/* Retrieved source files */}
        {tab === "files" && (
          <div className="mt-5 space-y-3">

            {result.selected_files.length === 0 && (
              <p className="text-sm text-muted">
                No selected files were returned.
              </p>
            )}

            {result.selected_files.map((path) => (
              <div
                key={path}
                className="flex items-center gap-3 rounded-lg border border-outline bg-canvas p-3"
              >
                <FileCode
                  size={18}
                  className="shrink-0 text-lavender"
                />

                <span className="break-all font-code text-xs">
                  {path}
                </span>
              </div>
            ))}
          </div>
        )}

        {/* Suggested tests */}
        {tab === "tests" && (
          <div className="mt-5">

            <p className="mb-4 text-xs font-bold text-sunshine">
              Suggested test cases — not execution results.
            </p>

            {result.fix.suggested_tests.length === 0 ? (
              <p className="text-sm text-muted">
                No test cases were suggested.
              </p>
            ) : (
              <ol className="list-decimal space-y-3 pl-5 text-sm leading-relaxed text-foreground">
                {result.fix.suggested_tests.map(
                  (test, index) => (
                    <li key={index}>
                      {test}
                    </li>
                  )
                )}
              </ol>
            )}
          </div>
        )}

        {/* Actual recorded agent activity */}
        {tab === "agent" && (
          <div className="mt-5 space-y-4">

            <p className="whitespace-pre-wrap text-sm leading-relaxed text-muted">
              {result.agent.summary ||
                "No agent summary was returned."}
            </p>

            {result.agent.termination_reason && (
              <p className="font-code text-xs text-lavender">
                TERMINATION:{" "}
                {result.agent.termination_reason}
              </p>
            )}

            {(result.agent.tool_history ?? []).map(
              (call, index) => (
                <div
                  key={index}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-outline bg-canvas p-3"
                >
                  <div>
                    <p className="font-code text-xs text-foreground">
                      {call.tool}
                    </p>

                    <p className="mt-1 text-xs text-muted">
                      Round {call.round}
                    </p>
                  </div>

                  <span
                    className={
                      "text-xs font-bold " +
                      (
                        call.success
                          ? "text-lime"
                          : "text-bubblegum"
                      )
                    }
                  >
                    {call.success
                      ? "SUCCESS"
                      : "FAILED"}
                  </span>
                </div>
              )
            )}
          </div>
        )}
      </Panel>

      {/* Expose model-reported limitations. */}
      {result.fix.limitations.length > 0 && (
        <Panel>
          <h3 className="font-heading text-lg font-bold text-sunshine">
            Analysis limitations
          </h3>

          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-muted">
            {result.fix.limitations.map(
              (limitation, index) => (
                <li key={index}>
                  {limitation}
                </li>
              )
            )}
          </ul>
        </Panel>
      )}
    </section>
  );
}