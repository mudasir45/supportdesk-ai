import type { ChatMode } from "@/lib/api";
import type { ChatTurn, NormalizedSource } from "@/lib/chat-session";

export function modeLabel(
  mode: ChatMode | undefined,
  fromTeam = false,
): string | null {
  if (fromTeam) return "From the team";
  switch (mode) {
    case "out_of_scope":
      return "Outside this business";
    case "partial":
      return "Partly from the documents";
    default:
      return null;
  }
}

export function hasTeamReply(turns: ChatTurn[]): boolean {
  return turns.some((turn) => turn.role === "assistant" && turn.fromTeam);
}

export function hasFollowupNote(turn: ChatTurn): boolean {
  if (turn.role !== "assistant" || turn.fromTeam || turn.streaming) return false;
  if (turn.showNote === true) return true;
  if (turn.showNote === false) return false;
  return Boolean(turn.ticketNote);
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

export function waitingOnTeam(turns: ChatTurn[]): boolean {
  return turns.some(
    (turn) =>
      turn.role === "assistant" &&
      (turn.fromTeam || turn.ticketCreated || Boolean(turn.ticketTopic) || turn.mode === "handoff"),
  );
}
