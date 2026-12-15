import { useQuery } from "@tanstack/react-query";
import { getHealth } from "../api/health.api";

export function useBackendHealth() {
  const query = useQuery({
    queryKey: ["backend-health"],

    // TanStack Query provides a cancellation signal.
    queryFn: ({ signal }) => getHealth(signal),

    // Check connectivity every 15 seconds.
    refetchInterval: 15_000,

    // Do not treat old health data as permanently valid.
    staleTime: 5_000,

    retry: false,

    refetchOnWindowFocus: true,
  });

  return {
    ...query,

    isOnline:
      query.isSuccess &&
      !query.isError &&
      query.data?.status === "healthy",
  };
}