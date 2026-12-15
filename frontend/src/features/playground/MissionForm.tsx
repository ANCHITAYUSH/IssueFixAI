import { useState } from "react";
import type { FormEvent } from "react";

import {
  ArrowUpRight,
  GitFork,
  Search,
  Zap,
} from "lucide-react";

import { Button } from "../../components/ui/Button";
import { Panel } from "../../components/ui/Panel";

import type {
  HuntMode,
  MissionInput,
} from "../../types/playground";

// Sample issue from our benchmark repository.
const EXAMPLE_URL =
  "https://github.com/ANCHITAYUSH/buggy-calculator/issues/5";

// Match the public GitHub issue URL format.
const ISSUE_URL_PATTERN =
  /^https:\/\/github\.com\/[A-Za-z0-9-]+\/[A-Za-z0-9_.-]+\/issues\/[1-9]\d*\/?$/;

interface MissionFormProps {
  onLaunch: (mission: MissionInput) => void;
  isRunning?: boolean;
}

export function MissionForm({
  onLaunch,
  isRunning = false,
}: MissionFormProps) {
  const [issueUrl, setIssueUrl] = useState("");
  const [mode, setMode] = useState<HuntMode>("deep");
  const [error, setError] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    // Prevent the browser from reloading the page.
    event.preventDefault();

    if (isRunning) {
      return;
    }

    const normalizedUrl = issueUrl.trim();

    // Validate input before sending it to the backend.
    if (!ISSUE_URL_PATTERN.test(normalizedUrl)) {
      setError("Please enter a valid GitHub issue URL.");
      return;
    }

    setError("");

    // Pass validated data to the parent component.
    onLaunch({
      issueUrl: normalizedUrl,
      mode,
    });
  }

  return (
    <Panel>
      <form onSubmit={handleSubmit}>

        {/* Form heading */}
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xs font-black tracking-widest text-muted">
            01 / CHOOSE YOUR MISSION
          </h2>

          <Button
            variant="secondary"
            disabled={isRunning}
            className="px-3 py-2 text-xs"
            onClick={() => {
              setIssueUrl(EXAMPLE_URL);
              setError("");
            }}
          >
            Try example
            <ArrowUpRight size={14} />
          </Button>
        </div>

        {/* GitHub URL input */}
        <label
          htmlFor="issue-url"
          className="mb-2 block text-sm font-bold"
        >
          GitHub issue URL
        </label>

        <div className="relative">
          <GitFork
            size={20}
            className="absolute top-4 left-4 text-muted"
          />

          <input
            id="issue-url"
            type="url"
            required
            disabled={isRunning}
            value={issueUrl}
            aria-invalid={Boolean(error)}
            aria-describedby={
              error ? "mission-error" : undefined
            }
            onChange={(event) => {
              setIssueUrl(event.target.value);
              setError("");
            }}
            placeholder="https://github.com/owner/repo/issues/1"
            className="
              w-full rounded-lg border border-outline
              bg-canvas py-4 pr-4 pl-12
              font-code text-sm text-foreground
              placeholder:text-muted
            "
          />
        </div>

        {/* Validation error */}
        {error && (
          <p
            id="mission-error"
            role="alert"
            className="mt-3 text-sm font-bold text-bubblegum"
          >
            {error}
          </p>
        )}

        {/* Investigation mode selection */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-4">

          <div className="flex flex-wrap gap-3">
            <Button
              variant={
                mode === "quick" ? "warning" : "secondary"
              }
              aria-pressed={mode === "quick"}
              disabled={isRunning}
              onClick={() => setMode("quick")}
            >
              <Zap size={17} />
              Quick scan
            </Button>

            <Button
              variant={
                mode === "deep" ? "warning" : "secondary"
              }
              aria-pressed={mode === "deep"}
              disabled={isRunning}
              onClick={() => setMode("deep")}
            >
              <Search size={17} />
              Deep hunt
            </Button>
          </div>

          {/* Submit button */}
          <Button
            type="submit"
            disabled={isRunning}
            className="grow sm:grow-0"
          >
            {isRunning ? "Hunting..." : "Launch bug hunt"}

            <ArrowUpRight size={19} />
          </Button>
        </div>

        {/* Explain the selected investigation mode. */}
        <p className="mt-4 text-xs leading-relaxed text-muted">
          {mode === "deep"
            ? "Hybrid retrieval + read-only AI agent investigation."
            : "Retrieve relevant files and generate a fix without agent investigation."}
        </p>
      </form>
    </Panel>
  );
}