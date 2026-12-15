import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { BrowserRouter } from "react-router-dom";

import {
  QueryClient,
  QueryClientProvider,
} from "@tanstack/react-query";

import { MotionConfig } from "motion/react";
import { Toaster } from "sonner";

// Import our locally installed fonts.
import "@fontsource-variable/space-grotesk";
import "@fontsource-variable/plus-jakarta-sans";
import "@fontsource-variable/jetbrains-mono";

import App from "./App";
import "./index.css";

// Create a single query client for the entire application.
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Avoid unnecessary repeated API requests.
      staleTime: 30_000,

      // Retry failed read requests once.
      retry: 1,

      refetchOnWindowFocus: false,
    },

    mutations: {
      // Do not automatically repeat job creation requests.
      retry: false,
    },
  },
});

// Locate the HTML root element.
const rootElement = document.getElementById("root");

if (!rootElement) {
  throw new Error("Application root element not found.");
}

createRoot(rootElement).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>

      <BrowserRouter>

        {/* Respect the user's system motion preference. */}
        <MotionConfig reducedMotion="user">

          <App />

          {/* Global notification system. */}
          <Toaster
            theme="dark"
            position="bottom-right"
            richColors
          />

        </MotionConfig>

      </BrowserRouter>

    </QueryClientProvider>
  </StrictMode>
);