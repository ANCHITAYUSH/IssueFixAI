import { apiRequest } from "./client";

import type {
  HistoryParams,
  HistoryResponse,
} from "../types/history.types";

// Fetch paginated hunt history.
export function getHistory(
  params: HistoryParams,
  signal?: AbortSignal
): Promise<HistoryResponse> {

  // Construct query parameters safely.
  const query = new URLSearchParams();

  query.set("page", String(params.page));

  query.set(
    "page_size",
    String(params.page_size)
  );

  // Only send the status filter when provided.
  if (params.status) {
    query.set("status", params.status);
  }

  // Avoid sending empty search values.
  if (params.search?.trim()) {
    query.set("search", params.search.trim());
  }

  return apiRequest<HistoryResponse>(
    `/api/v1/history?${query.toString()}`,
    {
      method: "GET",
      signal,
    }
  );
}