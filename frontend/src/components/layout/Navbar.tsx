import {
  Bug,
  FlaskConical,
  History,
  Sparkles,
} from "lucide-react";

import { NavLink, Link } from "react-router-dom";
import { cn } from "../../lib/utils";

// Define navigation routes in one place.
const navigation = [
  {
    label: "Playground",
    path: "/",
    icon: Sparkles,
  },
  {
    label: "History",
    path: "/history",
    icon: History,
  },
  {
    label: "AI Lab",
    path: "/lab",
    icon: FlaskConical,
  },
];

export function Navbar() {
  return (
    <header className="sticky top-0 z-40 border-b border-outline bg-surface/95 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-4">

        {/* Product identity */}
        <Link
          to="/"
          className="flex items-center gap-2"
        >
          <div className="rounded-lg bg-lavender p-2 text-ink">
            <Bug size={23} strokeWidth={2.5} />
          </div>

          <span className="font-heading text-2xl font-black tracking-tight">
            bug
            <span className="text-lavender">
              hunter.
            </span>
          </span>
        </Link>

        {/* Application navigation */}
        <nav
          aria-label="Main navigation"
          className="flex flex-wrap items-center gap-2"
        >
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/"}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-2",
                    "rounded-lg px-3 py-2",
                    "text-sm font-bold transition-colors",

                    isActive
                      ? "bg-lavender text-ink"
                      : "text-muted hover:bg-elevated hover:text-foreground"
                  )
                }
              >
                <Icon size={16} />
                {item.label}
              </NavLink>
            );
          })}
        </nav>

        {/* Temporary status until health API integration. */}
        <div className="flex items-center gap-2 rounded-full border border-outline px-3 py-2">
          <span className="h-2 w-2 rounded-full bg-sunshine" />

          <span className="text-xs font-bold text-muted">
            DEMO MODE
          </span>
        </div>
      </div>
    </header>
  );
}