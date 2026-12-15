import { useState } from "react";
import { motion, AnimatePresence } from "motion/react";

import { Panel } from "../../components/ui/Panel";
import { cn } from "../../lib/utils";
import type { SquadMember } from "../../types/playground";

// Character definitions.
// These represent backend components, not four separate LLMs.
const squad: SquadMember[] = [
  {
    id: "scout",
    name: "Scout",
    emoji: "🕵️",
    role: "Repository explorer",
    description:
      "I fetch GitHub issues, comments and repository snapshots. I discover the source files that our squad needs to investigate.",
    color: "bg-bubblegum",
  },
  {
    id: "brainy",
    name: "Brainy",
    emoji: "🧠",
    role: "Retrieval specialist",
    description:
      "I generate code embeddings and combine keyword and semantic search to identify relevant source files.",
    color: "bg-sunshine",
  },
  {
    id: "detective",
    name: "Detective",
    emoji: "🔎",
    role: "AI investigator",
    description:
      "I use read-only repository tools to investigate dependencies and identify the likely root cause of a bug.",
    color: "bg-lavender",
  },
  {
    id: "fixer",
    name: "Fixer",
    emoji: "🛠️",
    role: "Patch engineer",
    description:
      "I generate structured code corrections, Git patches and suggested tests. A proposed fix still requires verification.",
    color: "bg-lime",
  },
];

interface AISquadProps {
  activeMember?: string;
}

export function AISquad({
  activeMember,
}: AISquadProps) {
  const [selectedMember, setSelectedMember] =
    useState<SquadMember | null>(null);

  return (
    <section className="mt-9">

      {/* Section heading */}
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xs font-black tracking-widest text-muted">
          02 / MEET YOUR AI SQUAD
        </h2>

        <span className="rounded-full border border-outline bg-surface px-3 py-1 text-xs font-bold text-lavender">
          {activeMember ? "Squad working" : "Ready for action"}
        </span>
      </div>

      {/* Responsive character cards */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {squad.map((member) => {
          const isActive = activeMember === member.id;

          return (
            <motion.button
              key={member.id}
              type="button"

              // Accessible selection state.
              aria-expanded={
                selectedMember?.id === member.id
              }

              whileHover={{
                y: -6,
                rotate: -2,
              }}
              whileTap={{
                scale: 0.97,
              }}

              onClick={() =>
                setSelectedMember((previous) =>
                  previous?.id === member.id
                    ? null
                    : member
                )
              }

              className={cn(
                "relative flex min-h-40 flex-col",
                "items-center justify-center gap-2",
                "rounded-xl border-2 border-white/20",
                "p-4 text-center text-ink neo-shadow",
                member.color,

                isActive &&
                  "outline-2 outline-offset-4 outline-foreground"
              )}
            >
              {/* Working indicator */}
              {isActive && (
                <span className="absolute -top-3 rounded-full bg-ink px-3 py-1 text-[10px] font-black text-lime">
                  WORKING
                </span>
              )}

              <span
                aria-hidden="true"
                className="text-4xl sm:text-5xl"
              >
                {member.emoji}
              </span>

              <span className="font-heading text-xl font-black">
                {member.name}
              </span>

              <span className="text-xs font-bold">
                {member.role}
              </span>
            </motion.button>
          );
        })}
      </div>

      {/* Expandable character description */}
      <AnimatePresence>
        {selectedMember && (
          <motion.div
            key={selectedMember.id}
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            className="mt-5"
          >
            <Panel>
              <h3 className="font-heading text-lg font-bold text-lavender">
                {selectedMember.emoji}{" "}
                {selectedMember.name}'s superpower
              </h3>

              <p className="mt-2 text-sm leading-relaxed text-muted">
                {selectedMember.description}
              </p>
            </Panel>
          </motion.div>
        )}
      </AnimatePresence>
    </section>
  );
}