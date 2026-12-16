import type {
  AnalysisJob,
  JobStatus,
} from "./job.types";

// Available status filters.
export type HistoryStatus = "all" | JobStatus;

// Parameters accepted by our backend history API.
export interface HistoryParams {
  page: number;
  page_size: number;
  status?: JobStatus;
  search?: string;
}

// Paginated response returned by FastAPI.
export interface HistoryResponse {
  items: AnalysisJob[];

  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}