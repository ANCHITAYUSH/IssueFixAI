import { useState } from "react";
import { FlaskConical } from "lucide-react";

import { Panel } from "../components/ui/Panel";
import { Button } from "../components/ui/Button";

// Supported experimental retrieval strategies.
type RetrievalStrategy =
  | "keyword"
  | "semantic"
  | "hybrid";

export function LabPage() {
  const [strategy, setStrategy] =
    useState<RetrievalStrategy>("hybrid");

  const [topK, setTopK] = useState(5);
  const [rounds, setRounds] = useState(5);

  return (
    <section>
      <p className="mb-4 text-xs font-black tracking-widest text-lavender">
        EXPERIMENT / TINKER / LEARN
      </p>

      <h1 className="font-heading text-5xl font-black tracking-tight sm:text-7xl">
        The AI{" "}

        <span className="inline-block -rotate-3 bg-bubblegum px-3 text-ink">
          Lab.
        </span>
      </h1>

      <p className="mt-5 text-muted">
        Get curious about what happens under the hood.
      </p>

      <Panel className="mt-8">
        <h2 className="mb-6 flex items-center gap-3 text-xl font-bold">
          <FlaskConical className="text-bubblegum" />
          Experiment settings
        </h2>

        {/* Retrieval strategy selection */}
        <h3 className="mb-3 text-sm font-bold">
          Retrieval strategy
        </h3>

        <div className="flex flex-wrap gap-3">
          {(
            ["keyword", "semantic", "hybrid"] as const
          ).map((item) => (
            <Button
              key={item}
              variant={
                strategy === item ? "warning" : "secondary"
              }
              aria-pressed={strategy === item}
              onClick={() => setStrategy(item)}
              className="capitalize"
            >
              {item}
            </Button>
          ))}
        </div>

        {/* Experiment parameter controls */}
        <div className="mt-8 grid gap-8 md:grid-cols-2">
          <label>
            <span className="flex justify-between text-sm font-bold">
              Candidate files

              <span className="text-lavender">
                {topK}
              </span>
            </span>

            <input
              type="range"
              min={1}
              max={10}
              value={topK}
              onChange={(event) =>
                setTopK(Number(event.target.value))
              }
              className="mt-4 w-full accent-lavender"
            />
          </label>

          <label>
            <span className="flex justify-between text-sm font-bold">
              Agent round budget

              <span className="text-lavender">
                {rounds}
              </span>
            </span>

            <input
              type="range"
              min={1}
              max={5}
              value={rounds}
              onChange={(event) =>
                setRounds(Number(event.target.value))
              }
              className="mt-4 w-full accent-lavender"
            />
          </label>
        </div>

        {/* Display the selected experimental configuration. */}
        <pre className="mt-8 overflow-auto rounded-lg border border-outline bg-canvas p-4 text-sm text-lime">
          {JSON.stringify(
            {
              retrieval_strategy: strategy,
              top_k: topK,
              max_agent_rounds: rounds,
            },
            null,
            2
          )}
        </pre>

        <p className="mt-4 text-xs leading-relaxed text-muted">
          These controls currently preview experimental
          settings. The backend does not yet accept these
          parameters.
        </p>
      </Panel>
    </section>
  );
}