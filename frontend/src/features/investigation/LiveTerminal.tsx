import {
  useEffect,
  useRef,
  useState,
} from "react";

import {
  Terminal,
  Copy,
  Check,
} from "lucide-react";

import { Panel } from "../../components/ui/Panel";
import { Button } from "../../components/ui/Button";

import type {
  InvestigationLog,
} from "../../types/job.types";

interface LiveTerminalProps {
  logs: InvestigationLog[];
  isRunning: boolean;
}

export function LiveTerminal({
  logs,
  isRunning,
}: LiveTerminalProps) {
  const terminalRef =
    useRef<HTMLDivElement | null>(null);

  const [autoScroll, setAutoScroll] =
    useState(true);

  const [copied, setCopied] =
    useState(false);

  // Automatically scroll to the latest log.
  useEffect(() => {
    if (autoScroll && terminalRef.current) {
      terminalRef.current.scrollTop =
        terminalRef.current.scrollHeight;
    }
  }, [logs, autoScroll]);

  // Reset the copied indicator after a short duration.
  useEffect(() => {
    if (!copied) {
      return;
    }

    const timeout = window.setTimeout(() => {
      setCopied(false);
    }, 1500);

    return () => window.clearTimeout(timeout);
  }, [copied]);

  async function copyLogs() {
    const content = logs
      .map((log) => {
        const timestamp = new Date(
          log.timestamp
        ).toLocaleTimeString();

        return (
          `[${timestamp}] ` +
          `[${log.stage}] ` +
          log.message
        );
      })
      .join("\n");

    try {
      await navigator.clipboard.writeText(content);
      setCopied(true);
    } catch {
      // The terminal text remains manually selectable.
      setCopied(false);
    }
  }

  return (
    <Panel>

      {/* Terminal header */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 font-heading text-lg font-bold">
          <Terminal
            size={20}
            className="text-lime"
          />

          Live investigation
        </h2>

        <Button
          variant="secondary"
          className="px-3 py-2 text-xs"
          disabled={logs.length === 0}
          onClick={() => {
            void copyLogs();
          }}
        >
          {copied ? (
            <Check size={14} />
          ) : (
            <Copy size={14} />
          )}

          {copied ? "Copied" : "Copy logs"}
        </Button>
      </div>

      {/* Terminal output */}
      <div
        ref={terminalRef}
        className="
          h-64 overflow-y-auto rounded-lg
          border border-outline bg-[#0c0c12]
          p-4 font-code text-xs leading-loose
          text-lime
        "
      >
        {logs.length === 0 ? (
          <p>
            {">"} Squad standing by...
          </p>
        ) : (
          logs.map((log) => (
            <div
              key={log.id}
              className="mb-2 break-words"
            >
              <span className="text-muted">
                [
                {new Date(
                  log.timestamp
                ).toLocaleTimeString()}
                ]
              </span>

              {" "}

              <span className="text-lavender">
                [{log.stage.toUpperCase()}]
              </span>

              {" "}

              {log.message}
            </div>
          ))
        )}

        {isRunning && (
          <span
            aria-hidden="true"
            className="inline-block h-3 w-2 animate-pulse bg-lime"
          />
        )}
      </div>

      {/* Terminal controls */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">

        <span className="text-xs text-muted">
          {logs.length} progress events
        </span>

        <label className="flex cursor-pointer items-center gap-2 text-xs font-bold text-muted">
          <input
            type="checkbox"
            checked={autoScroll}
            onChange={(event) =>
              setAutoScroll(event.target.checked)
            }
            className="accent-lavender"
          />

          Auto-scroll
        </label>
      </div>
    </Panel>
  );
}