export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatTimestamp(value: string | null): string {
  if (!value) return "Unknown time";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

const HANDOFF_REASONS: Record<string, string> = {
  low_confidence: "Low confidence",
  not_in_docs: "Not in documents",
  user_requested: "Requested by customer",
  frustrated: "Customer was frustrated",
};

export function handoffReasonLabel(reason: string): string {
  return HANDOFF_REASONS[reason] ?? reason;
}

export type DocumentState = "Embedded" | "Embedding incomplete" | "No chunks";

export function documentState(chunkCount: number, embeddedCount: number): DocumentState {
  if (chunkCount === 0) return "No chunks";
  if (embeddedCount < chunkCount) return "Embedding incomplete";
  return "Embedded";
}
