import { History } from "lucide-react";
import { Link } from "react-router-dom";

import { Panel } from "../components/ui/Panel";

export function HistoryPage() {
  return (
    <section>
      <p className="mb-4 text-xs font-black tracking-widest text-lavender">
        YOUR ADVENTURES
      </p>

      <h1 className="font-heading text-5xl font-black tracking-tight sm:text-7xl">
        Hunt history
        <span className="text-lavender">.</span>
      </h1>

      <p className="mt-4 text-muted">
        Every mission leaves a trail.
      </p>

      <Panel className="mt-8 py-16 text-center">
        <History
          size={48}
          className="mx-auto mb-5 text-lavender"
        />

        <h2 className="text-xl font-bold">
          Your adventures await
        </h2>

        <p className="mx-auto mt-3 max-w-md text-sm text-muted">
          Previous analyses will appear here once we
          connect the PostgreSQL-backed history API.
        </p>

        <Link
          to="/"
          className="
            mt-6 inline-block rounded-lg bg-lavender
            px-5 py-3 font-bold text-ink neo-shadow
          "
        >
          Launch a hunt ↗
        </Link>
      </Panel>
    </section>
  );
}