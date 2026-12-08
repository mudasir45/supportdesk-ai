import type { ChatMode } from "@/lib/api";
import type { ChatTurn, NormalizedSource } from "@/lib/chat-session";

export function modeLabel(
  mode: ChatMode | undefined,
  fromTeam = false,
): string | null {
  if (fromTeam) return "Team reply";
  switch (mode) {
    case "conversation":
      return "General reply";
    case "out_of_scope":
      return "Outside this business";
    case "partial":
      return "Partly from the documents";
    case "handoff":
      return "Passed to the team";
    default:
      return null;
  }
}

export function hasTeamReply(turns: ChatTurn[]): boolean {
  return turns.some((turn) => turn.role === "assistant" && turn.fromTeam);
}

export function sourceDetail(source: NormalizedSource): string {
  const parts: string[] = [];
  if (source.section_path) parts.push(source.section_path);
  if (source.page_number != null) parts.push(`Page ${source.page_number}`);
  parts.push(`Chunk ${source.chunk_index + 1}`);
  return parts.join(", ");
}

export function messageClock(iso: string): string {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(undefined, {
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

export function businessInitial(name: string): string {
  const letter = name.trim().charAt(0);
  return letter ? letter.toUpperCase() : "A";
}

export function handoffSummary(turns: ChatTurn[]): { ticketId: string | null } | null {
  let found = false;
  let ticketId: string | null = null;
  for (const turn of turns) {
    if (turn.role !== "assistant") continue;
    if (turn.mode !== "handoff" && !turn.ticketId) continue;
    found = true;
    if (turn.ticketId) ticketId = turn.ticketId;
  }
  return found ? { ticketId } : null;
}
