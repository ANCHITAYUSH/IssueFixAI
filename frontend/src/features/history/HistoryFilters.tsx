import {
  Search,
  RefreshCw,
} from "lucide-react";

import { Button } from "../../components/ui/Button";
import { Panel } from "../../components/ui/Panel";

import type {
  HistoryStatus,
} from "../../types/history.types";

interface HistoryFiltersProps {
  search: string;
  status: HistoryStatus;

  onSearchChange: (value: string) => void;

  onStatusChange: (value: HistoryStatus) => void;

  onRefresh: () => void;

  isFetching: boolean;
}

// Available status filters.
const filters: {
  label: string;
  value: HistoryStatus;
}[] = [
  { label: "All hunts", value: "all" },
  { label: "Completed", value: "completed" },
  { label: "Running", value: "running" },
  { label: "Queued", value: "queued" },
  { label: "Failed", value: "failed" },
];

export function HistoryFilters({
  search,
  status,
  onSearchChange,
  onStatusChange,
  onRefresh,
  isFetching,
}: HistoryFiltersProps) {

  return (
    <Panel className="space-y-4">

      {/* Search field and refresh button */}
      <div className="flex flex-wrap gap-3">

        <div className="relative min-w-0 flex-1">

          <Search
            size={18}
            className="absolute left-4 top-4 text-muted"
          />

          <input
            type="search"
            value={search}
            maxLength={200}
            aria-label="Search hunt history"
            placeholder="Search repository, issue or job ID..."
            onChange={(event) =>
              onSearchChange(event.target.value)
            }
            className="
              w-full rounded-lg border border-outline
              bg-canvas py-3 pl-11 pr-4
              text-sm text-foreground
              placeholder:text-muted
            "
          />

        </div>

        <Button
          variant="secondary"
          onClick={onRefresh}
          disabled={isFetching}
        >
          <RefreshCw
            size={17}
            className={
              isFetching ? "animate-spin" : ""
            }
          />

          Refresh
        </Button>

      </div>

      {/* Status filter buttons */}
      <div className="flex flex-wrap gap-2">

        {filters.map((filter) => (
          <Button
            key={filter.value}
            variant={
              status === filter.value
                ? "primary"
                : "secondary"
            }
            aria-pressed={status === filter.value}
            className="px-3 py-2 text-xs"
            onClick={() =>
              onStatusChange(filter.value)
            }
          >
            {filter.label}
          </Button>
        ))}

      </div>

    </Panel>
  );
}