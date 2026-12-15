import { useEffect, useState } from "react";
import { motion } from "motion/react";

import { Hero } from "../features/playground/Hero";
import { MissionForm } from "../features/playground/MissionForm";
import { AISquad } from "../features/playground/AISquad";
import { Panel } from "../components/ui/Panel";

import type { MissionInput } from "../types/playground";

// Temporary stages for frontend development.
// These will be replaced by real SSE events.
const stages = [
  {
    member: "scout",
    message: "Fetching GitHub issue...",
    progress: 10,
  },
  {
    member: "scout",
    message: "Exploring repository...",
    progress: 25,
  },
  {
    member: "brainy",
    message: "Generating code embeddings...",
    progress: 40,
  },
  {
    member: "brainy",
    message: "Ranking relevant files...",
    progress: 55,
  },
  {
    member: "detective",
    message: "Investigating source files...",
    progress: 70,
  },
  {
    member: "fixer",
    message: "Preparing proposed fix...",
    progress: 85,
  },
  {
    member: "fixer",
    message: "Simulation complete!",
    progress: 100,
  },
];

export function PlaygroundPage() {
  const [mission, setMission] =
    useState<MissionInput | null>(null);

  const [stageIndex, setStageIndex] = useState(-1);
  const [isRunning, setIsRunning] = useState(false);

  // Quick scan excludes the investigation stage.
  const pipeline =
    mission?.mode === "quick"
      ? stages.filter(
          (stage) => stage.member !== "detective"
        )
      : stages;

  const currentStage = pipeline[stageIndex];

  const progress = currentStage?.progress ?? 0;

  // A simulated successful run is not a verified fix.
  const isComplete = progress === 100;

  function handleLaunch(input: MissionInput) {
    setMission(input);
    setStageIndex(0);
    setIsRunning(true);
  }

  useEffect(() => {
    if (!isRunning) {
      return;
    }

    // Stop once the last simulated stage is reached.
    if (stageIndex >= pipeline.length - 1) {
      setIsRunning(false);
      return;
    }

    // Advance to the next simulated stage.
    const timeout = window.setTimeout(() => {
      setStageIndex((previous) => previous + 1);
    }, 1100);

    // Prevent timers from surviving component unmounts.
    return () => window.clearTimeout(timeout);

  }, [isRunning, stageIndex, pipeline.length]);

  return (
    <div className="space-y-6">

      {/* Main hero and mascot */}
      <Hero
        mood={
          isRunning
            ? "working"
            : isComplete
              ? "success"
              : "idle"
        }
      />

      {/* Mission input */}
      <MissionForm
        onLaunch={handleLaunch}
        isRunning={isRunning}
      />

      {/* Interactive squad */}
      <AISquad
        activeMember={
          isRunning ? currentStage?.member : undefined
        }
      />

      {/* Pipeline progress */}
      <Panel className="mt-8">
        <div className="flex items-center justify-between gap-4">
          <h2 className="font-heading text-lg font-bold">
            Mission progress
          </h2>

          <span className="font-code text-lg font-bold text-lavender">
            {progress}%
          </span>
        </div>

        {/* Accessible progress bar */}
        <div
          role="progressbar"
          aria-label="Mission progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={progress}
          className="mt-4 h-3 overflow-hidden rounded-full bg-elevated"
        >
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${progress}%` }}
            transition={{ duration: 0.4 }}
            className="h-full rounded-full bg-lavender"
          />
        </div>

        <p
          role="status"
          className="mt-4 text-sm font-bold text-muted"
        >
          {currentStage?.message ?? "Ready to hunt."}
        </p>

        {/* Temporary simulation disclaimer */}
        <p className="mt-2 text-xs text-muted">
          Frontend simulation — no live API requests.
        </p>
      </Panel>

      {/* Live investigation preview */}
      <Panel>
        <h2 className="mb-4 font-heading text-lg font-bold">
          ⚡ Live investigation
        </h2>

        <div className="min-h-44 rounded-lg border border-outline bg-canvas p-4 font-code text-xs leading-loose text-lime">

          {stageIndex === -1 ? (
            <p>
              {">"} Squad standing by...
            </p>
          ) : (
            pipeline
              .slice(0, stageIndex + 1)
              .map((stage, index) => (
                <motion.p
                  key={stage.message}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                >
                  <span className="text-muted">
                    [{String(index + 1).padStart(2, "0")}]
                  </span>{" "}

                  {stage.message}
                </motion.p>
              ))
          )}
        </div>
      </Panel>

      {/* Simulation completion message */}
      {isComplete && (
        <motion.div
          initial={{ opacity: 0, scale: 0.97 }}
          animate={{ opacity: 1, scale: 1 }}
        >
          <Panel className="border-lime">
            <h2 className="font-heading text-2xl font-black text-lime">
              ✦ Mission complete!
            </h2>

            <p className="mt-3 text-sm text-muted">
              The simulated pipeline completed successfully.
              No repository was analyzed and no actual patch
              was generated.
            </p>
          </Panel>
        </motion.div>
      )}
    </div>
  );
}