const API_URL = (
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8080"
).replace(/\/$/, "");

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export type Business = {
  id: string;
  name: string;
};

export type DocumentSummary = {
  id: string;
  filename: string;
  created_at: string | null;
};

export type DocumentUpload = {
  document_id: string;
  filename: string;
  chunks_created: number;
  chunks_embedded: number;
  status: string;
};

export type DocumentChunk = {
  id: string;
  document_id: string;
  chunk_index: number;
  chunk_text: string;
  chunk_embedding: number[] | null;
  created_at: string | null;
};

export type DocumentWithStats = DocumentSummary & {
  chunkCount: number;
  embeddedCount: number;
};

export type EmbedResult = {
  document_id: string;
  chunks_embedded: number;
  status: string;
};

export type SearchResult = {
  chunk_id: string;
  document_id: string;
  chunk_index: number;
  chunk_text: string;
  similarity: number;
  distance: number;
};

export type ChatMode =
  | "conversation"
  | "out_of_scope"
  | "grounded"
  | "partial"
  | "handoff";

export type ChatSource = {
  chunk_id: string;
  document_id: string;
  filename: string;
  chunk_index: number;
  similarity: number;
};

export type ChatResponse = {
  answer: string;
  mode: ChatMode;
  conversation_id: string;
  message_id: string;
  sources: ChatSource[];
  handoff_created: boolean;
  ticket_id: string | null;
  handoff_reason: string | null;
};

export type HandoffStatus = "open" | "closed";

export type HandoffTicket = {
  ticket_id: string;
  conversation_id: string;
  reason: string;
  status: HandoffStatus;
  created_at: string | null;
};

export type ClosedTicket = {
  ticket_id: string;
  status: HandoffStatus;
};

export type FeedbackRating = "helpful" | "not_helpful";

export type FeedbackResult = {
  message_id: string;
  feedback: FeedbackRating;
};

async function errorMessage(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json();
    if (body && typeof body === "object" && "detail" in body) {
      const detail = (body as { detail: unknown }).detail;
      if (typeof detail === "string" && detail.length > 0) {
        return detail;
      }
    }
  } catch {
    // The body was not JSON.
  }
  return response.statusText || "Request failed";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, init);
  if (!response.ok) {
    throw new ApiError(response.status, await errorMessage(response));
  }
  return (await response.json()) as T;
}

export function listBusinesses(): Promise<Business[]> {
  return request<Business[]>("/business");
}

export function createBusiness(name: string): Promise<Business> {
  return request<Business>("/business", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ name }),
  });
}

export function listDocuments(businessId: string): Promise<DocumentSummary[]> {
  return request<DocumentSummary[]>(`/business/${businessId}/documents`);
}

export function uploadDocument(
  businessId: string,
  file: File,
): Promise<DocumentUpload> {
  const body = new FormData();
  body.append("file", file);
  return request<DocumentUpload>(`/business/${businessId}/documents`, {
    method: "POST",
    body,
  });
}

export function listDocumentChunks(businessId: string): Promise<DocumentChunk[]> {
  return request<DocumentChunk[]>(`/business/${businessId}/documentchunks`);
}

export async function listDocumentsWithStats(
  businessId: string,
): Promise<DocumentWithStats[]> {
  const [documents, chunks] = await Promise.all([
    listDocuments(businessId),
    listDocumentChunks(businessId),
  ]);
  const counts = new Map<string, { chunkCount: number; embeddedCount: number }>();
  for (const chunk of chunks) {
    const current = counts.get(chunk.document_id) ?? {
      chunkCount: 0,
      embeddedCount: 0,
    };
    current.chunkCount += 1;
    if (chunk.chunk_embedding != null) {
      current.embeddedCount += 1;
    }
    counts.set(chunk.document_id, current);
  }
  return documents.map((document) => {
    const count = counts.get(document.id) ?? { chunkCount: 0, embeddedCount: 0 };
    return { ...document, ...count };
  });
}

export function embedDocument(
  businessId: string,
  documentId: string,
): Promise<EmbedResult> {
  return request<EmbedResult>(
    `/business/${businessId}/documents/${documentId}/embed`,
    { method: "POST" },
  );
}

export function searchChunks(
  businessId: string,
  question: string,
  topK = 5,
): Promise<SearchResult[]> {
  return request<SearchResult[]>(`/business/${businessId}/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ question, top_k: topK }),
  });
}

export function sendChat(
  businessId: string,
  question: string,
  conversationId?: string,
  topK?: number,
): Promise<ChatResponse> {
  return request<ChatResponse>(`/business/${businessId}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({
      question,
      conversation_id: conversationId ?? null,
      ...(topK === undefined ? {} : { top_k: topK }),
    }),
  });
}

export function listHandoffTickets(
  businessId: string,
  status: HandoffStatus = "open",
): Promise<HandoffTicket[]> {
  const params = new URLSearchParams({ status });
  return request<HandoffTicket[]>(
    `/business/${businessId}/handoff-tickets?${params.toString()}`,
  );
}

export function closeHandoffTicket(
  businessId: string,
  ticketId: string,
): Promise<ClosedTicket> {
  return request<ClosedTicket>(
    `/business/${businessId}/handoff-tickets/${ticketId}/close`,
    { method: "PATCH" },
  );
}

export function sendFeedback(
  businessId: string,
  messageId: string,
  rating: FeedbackRating,
): Promise<FeedbackResult> {
  return request<FeedbackResult>(
    `/business/${businessId}/messages/${messageId}/feedback`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ rating }),
    },
  );
}
