import { Outlet } from "react-router-dom";
import { Navbar } from "./Navbar";

export function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-canvas text-foreground">

      {/* Shared navigation */}
      <Navbar />

      {/* React Router renders the current page here. */}
      <main className="dot-grid flex-1">
        <div className="mx-auto max-w-7xl px-5 py-8 sm:py-12">
          <Outlet />
        </div>
      </main>

      {/* Shared application footer */}
      <footer className="border-t border-outline bg-surface">
        <div className="mx-auto flex max-w-7xl flex-wrap justify-between gap-3 px-5 py-5 text-xs font-bold text-muted">
          <span>
            BUILT FOR CURIOUS DEVELOPERS ✳
          </span>

          <span>
            BUG HUNTER / V0.9.0
          </span>
        </div>
      </footer>
    </div>
  );
}