import { apiRequest } from "./client";

// Backend health response.
export interface HealthResponse {
  status: string;
  service: string;
  version: string;
}

// Fetch the current backend health.
export function getHealth(signal?: AbortSignal) {
  return apiRequest<HealthResponse>("/health", {
    method: "GET",
    signal,
  });
}