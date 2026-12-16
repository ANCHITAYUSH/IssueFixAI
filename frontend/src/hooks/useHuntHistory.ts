import {
  keepPreviousData,
  useQuery,
} from "@tanstack/react-query";

import { getHistory } from "../api/history.api";

import type {
  HistoryParams,
} from "../types/history.types";

export function useHuntHistory(
  params: HistoryParams
) {
  return useQuery({

    // Each combination of filters and pagination
    // receives its own cache entry.
    queryKey: ["hunt-history", params],

    queryFn: ({ signal }) =>
      getHistory(params, signal),

    // Keep the current page visible while
    // the next page is being downloaded.
    placeholderData: keepPreviousData,

    staleTime: 5_000,

    // Refresh history to reflect background jobs.
    refetchInterval: 10_000,

    refetchOnWindowFocus: true,

    retry: 1,
  });
}