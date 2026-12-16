import {
  useEffect,
  useState,
} from "react";

import { motion } from "motion/react";

import {
  Archive,
  ChevronLeft,
  ChevronRight,
  LoaderCircle,
  SearchX,
} from "lucide-react";

import { Link, useSearchParams } from "react-router-dom";

import { Panel } from "../components/ui/Panel";
import { Button } from "../components/ui/Button";

import {
  ErrorAlert,
} from "../components/common/ErrorAlert";

import {
  HistoryFilters,
} from "../features/history/HistoryFilters";

import {
  HuntCard,
} from "../features/history/HuntCard";

import {
  HuntDetails,
} from "../features/history/HuntDetails";

import {
  useHuntHistory,
} from "../hooks/useHuntHistory";

import {
  normalizeError,
} from "../types/error.types";

import type {
  HistoryStatus,
} from "../types/history.types";

const PAGE_SIZE = 9;

export function HistoryPage() {

  // Current search input.
  const [search, setSearch] = useState("");

  // Debounced search sent to the API.
  const [debouncedSearch, setDebouncedSearch] =
    useState("");

  // Current status filter.
  const [status, setStatus] =
    useState<HistoryStatus>("all");

  // Current pagination page.
  const [page, setPage] = useState(1);

  // Store selected job in the browser URL.
  const [searchParams, setSearchParams] =
    useSearchParams();

  const selectedJobId = searchParams.get("job");

  // Debounce search to avoid sending an API
  // request for every individual keystroke.
  useEffect(() => {

    const timeout = window.setTimeout(() => {

      setDebouncedSearch(search.trim());

      setPage(1);

    }, 400);

    return () => window.clearTimeout(timeout);

  }, [search]);

  // Fetch filtered and paginated history.
  const history = useHuntHistory({

    page,

    page_size: PAGE_SIZE,

    status:
      status === "all"
        ? undefined
        : status,

    search:
      debouncedSearch || undefined,
  });

  const items = history.data?.items ?? [];

  const total = history.data?.total ?? 0;

  const totalPages =
    history.data?.total_pages ?? 0;

  // Open a selected investigation.
  function selectJob(jobId: string) {

    setSearchParams({
      job: jobId,
    });
  }

  // Return to the history listing.
  function closeJob() {

    setSearchParams({});
  }

  // Render the selected investigation.
  if (selectedJobId) {

    return (
      <HuntDetails
        key={selectedJobId}
        jobId={selectedJobId}
        onBack={closeJob}
      />
    );
  }

  return (
    <div className="space-y-6">

      {/* Page heading */}
      <motion.section
        initial={{
          opacity: 0,
          y: 12,
        }}
        animate={{
          opacity: 1,
          y: 0,
        }}
        className="flex flex-wrap items-center justify-between gap-5"
      >

        <div>

          <p className="text-xs font-black tracking-[0.25em] text-lavender">
            THE BUG ARCHIVES
          </p>

          <h1 className="mt-3 font-heading text-5xl font-black tracking-tight sm:text-7xl">
            Hunt history
            <span className="text-lavender">
              .
            </span>
          </h1>

          <p className="mt-4 max-w-xl text-sm leading-relaxed text-muted">
            Every bug has a story.
            Revisit previous investigations,
            inspect proposed fixes and track
            your ongoing hunts.
          </p>

        </div>

        {/* Decorative archive icon */}
        <motion.div
          whileHover={{
            rotate: -8,
            scale: 1.05,
          }}
          className="rounded-2xl border-2 border-lavender bg-lavender p-6 text-ink neo-shadow"
        >
          <Archive size={48} strokeWidth={2.5} />
        </motion.div>

      </motion.section>

      {/* Accurate counts for current filters */}
      <div className="grid grid-cols-2 gap-3">

        <Panel className="border-lavender">

          <p className="text-xs font-bold text-muted">
            MATCHING HUNTS
          </p>

          <p className="mt-2 font-heading text-4xl font-black text-lavender">
            {history.data ? total : "—"}
          </p>

        </Panel>

        <Panel className="border-lime">

          <p className="text-xs font-bold text-muted">
            HUNTS ON THIS PAGE
          </p>

          <p className="mt-2 font-heading text-4xl font-black text-lime">
            {history.data ? items.length : "—"}
          </p>

        </Panel>

      </div>

      {/* Search and filtering controls */}
      <HistoryFilters
        search={search}
        status={status}
        onSearchChange={setSearch}
        onStatusChange={(value) => {

          setStatus(value);

          setPage(1);
        }}
        onRefresh={() => {
          void history.refetch();
        }}
        isFetching={history.isFetching}
      />

      {/* Initial loading state */}
      {history.isPending && (
        <Panel>

          <div className="flex items-center gap-3">

            <LoaderCircle className="animate-spin text-lavender" />

            Loading your hunt history...

          </div>

        </Panel>
      )}

      {/* API error state */}
      {history.isError && (
        <ErrorAlert
          error={normalizeError(history.error)}
          onRetry={() => {
            void history.refetch();
          }}
        />
      )}

      {/* Empty history state */}
      {history.isSuccess &&
        !history.isPlaceholderData &&
        items.length === 0 && (

          <Panel className="py-12 text-center">

            <SearchX
              size={44}
              className="mx-auto text-lavender"
            />

            <h2 className="mt-4 font-heading text-2xl font-black">
              No hunts found.
            </h2>

            <p className="mt-3 text-sm text-muted">

              {search || status !== "all"
                ? "Try changing your search or filters."
                : "Your first bug hunt is waiting for you."}

            </p>

            {search || status !== "all" ? (

              <Button
                className="mt-5"
                onClick={() => {

                  setSearch("");

                  setDebouncedSearch("");

                  setStatus("all");

                  setPage(1);
                }}
              >
                Clear filters
              </Button>

            ) : (

              <Link
                to="/"
                className="mt-5 inline-flex rounded-lg bg-lavender px-5 py-3 text-sm font-black text-ink"
              >
                Launch a hunt
              </Link>

            )}

          </Panel>

        )}

      {/* Investigation cards */}
      {items.length > 0 && (

        <div
          className={
            "grid gap-4 md:grid-cols-2 lg:grid-cols-3 " +
            (
              history.isPlaceholderData
                ? "opacity-60"
                : ""
            )
          }
        >

          {items.map((job) => (

            <HuntCard
              key={job.job_id}
              job={job}
              onSelect={selectJob}
            />

          ))}

        </div>

      )}

      {/* Pagination */}
      {totalPages > 1 && (

        <Panel>

          <div className="flex flex-wrap items-center justify-between gap-3">

            <Button
              variant="secondary"
              disabled={
                page <= 1 ||
                history.isPlaceholderData
              }
              onClick={() => {

                setPage((current) =>
                  Math.max(1, current - 1)
                );
              }}
            >
              <ChevronLeft size={17} />

              Previous
            </Button>

            <span className="text-sm font-bold text-muted">
              Page {page} of {totalPages}
            </span>

            <Button
              variant="secondary"
              disabled={
                page >= totalPages ||
                history.isPlaceholderData
              }
              onClick={() => {

                setPage((current) =>
                  Math.min(
                    totalPages,
                    current + 1
                  )
                );
              }}
            >
              Next

              <ChevronRight size={17} />
            </Button>

          </div>

        </Panel>

      )}

    </div>
  );
}