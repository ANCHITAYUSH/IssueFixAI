import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [
    // React and TypeScript support.
    react(),

    // Tailwind CSS v4 integration.
    tailwindcss(),
  ],

  server: {
    // Keep the development port consistent with backend CORS.
    port: 5173,
    strictPort: true,
  },
});