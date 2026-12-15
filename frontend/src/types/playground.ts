// Quick scan skips agent investigation.
// Deep hunt includes the read-only AI agent.
export type HuntMode = "quick" | "deep";

// Represents the form's submitted data.
export interface MissionInput {
  issueUrl: string;
  mode: HuntMode;
}

// Each squad member represents a backend stage.
export interface SquadMember {
  id: string;
  name: string;
  emoji: string;
  role: string;
  description: string;
  color: string;
}