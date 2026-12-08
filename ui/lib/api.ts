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

export type BusinessVoice = "assistant" | "first_person";

export type Business = {
  id: string;
  name: string;
};

export type BusinessSettings = {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  voice: BusinessVoice;
};

export type DocumentSummary = {
  id: string;
  filename: string;
  display_title?: string | null;
  status?: string;
  created_at: string | null;
};

export type ChatStarters = {
  questions: string[];
  processed_count: number;
  document_count: number;
};

export type DocumentUpload = {
  document_id: string;
  filename: string;
  chunks_created: number;
  chunks_embedded: number;
  status: string;
  summary?: string | null;
  topics?: string[];
};

export type DocumentUploadProgress = {
  phase: string;
  detail: string;
  done?: number;
  total?: number;
  chunks?: number;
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
  | "handoff"
  | "clarify";

export type ChatSource = {
  chunk_id: string;
  document_id: string;
  filename?: string;
  display_title?: string;
  chunk_index?: number;
  similarity?: number;
  page_number?: number | null;
  section_path?: string | null;
};

export type ChatResponse = {
  answer: string;
  mode: ChatMode;
  conversation_id: string;
  message_id: string;
  sources: ChatSource[];
  handoff_created: boolean;
  ticket_created?: boolean;
  ticket_topic?: string | null;
  ticket_note?: string | null;
  has_email?: boolean;
  show_note?: boolean;
  offer_email?: boolean;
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
  question: string | null;
  summary: string | null;
  owner_reply: string | null;
  topic?: string | null;
  trigger?: string | null;
  count?: number;
  first_seen?: string | null;
  last_seen?: string | null;
  contact_email?: string | null;
  admin_reply?: string | null;
  replied_at?: string | null;
};

export type TicketMessage = {
  message_id: string;
  role: "user" | "assistant" | "system" | "owner";
  content: string;
  created_at: string | null;
};

export type ConversationMessages = {
  conversation_id: string;
  messages: TicketMessage[];
};

export type HandoffTicketDetail = HandoffTicket & {
  messages: TicketMessage[];
};

export type ClosedTicket = HandoffTicket;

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

export function getBusiness(businessId: string): Promise<BusinessSettings> {
  return request<BusinessSettings>(`/business/${businessId}`);
}

export function updateBusiness(
  businessId: string,
  patch: { name?: string; voice?: BusinessVoice },
): Promise<BusinessSettings> {
  return request<BusinessSettings>(`/business/${businessId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(patch),
  });
}

export function updateBusinessVoice(
  businessId: string,
  voice: BusinessVoice,
): Promise<BusinessSettings> {
  return updateBusiness(businessId, { voice });
}

export async function deleteBusiness(businessId: string): Promise<void> {
  const response = await fetch(`${API_URL}/business/${businessId}`, {
    method: "DELETE",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new ApiError(response.status, await errorMessage(response));
  }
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

export function fetchChatStarters(businessId: string): Promise<ChatStarters> {
  return request<ChatStarters>(`/business/${businessId}/starters`);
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

export async function streamDocumentUpload(
  businessId: string,
  file: File,
  onProgress: (progress: DocumentUploadProgress) => void,
): Promise<DocumentUpload> {
  const body = new FormData();
  body.append("file", file);
  const response = await fetch(`${API_URL}/business/${businessId}/documents/stream`, {
    method: "POST",
    headers: { Accept: "text/event-stream" },
    body,
  });
  if (!response.ok) {
    throw new ApiError(response.status, await errorMessage(response));
  }
  if (!response.body) {
    throw new ApiError(502, "The upload could not be followed.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let donePayload: DocumentUpload | null = null;

  const apply = (blocks: string[]) => {
    for (const block of blocks) {
      const message = parseSseBlock(block);
      if (!message) continue;
      let payload: unknown;
      try {
        payload = JSON.parse(message.data);
      } catch {
        throw new ApiError(502, "The upload could not be followed.");
      }
      const record = asRecord(payload);
      if (message.event === "status" && typeof record.phase === "string") {
        onProgress({
          phase: record.phase,
          detail: typeof record.detail === "string" ? record.detail : "",
          done: typeof record.done === "number" ? record.done : undefined,
          total: typeof record.total === "number" ? record.total : undefined,
          chunks: typeof record.chunks === "number" ? record.chunks : undefined,
        });
      } else if (message.event === "error") {
        const detail = typeof record.detail === "string" ? record.detail : "";
        throw new ApiError(400, detail || "Could not upload the document");
      } else if (message.event === "done") {
        donePayload = payload as DocumentUpload;
      }
    }
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split(/\r?\n\r?\n/);
    buffer = parts.pop() ?? "";
    apply(parts);
  }
  buffer += decoder.decode();
  if (buffer.trim()) apply([buffer]);
  if (!donePayload) {
    throw new ApiError(502, "The upload stopped before it finished.");
  }
  return donePayload;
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

type ChatStreamHandlers = {
  onStatus: (phase: string) => void;
  onDelta: (text: string) => void;
  onReplace: (text: string) => void;
};

type SseMessage = { event: string; data: string };

function parseSseBlock(block: string): SseMessage | null {
  let event = "message";
  const data: string[] = [];
  for (const line of block.split(/\r?\n/)) {
    if (!line || line.startsWith(":")) continue;
    if (line.startsWith("event:")) {
      event = line.slice(6).trim();
    } else if (line.startsWith("data:")) {
      data.push(line.slice(5).replace(/^ /, ""));
    }
  }
  if (data.length === 0) return null;
  return { event, data: data.join("\n") };
}

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" ? (value as Record<string, unknown>) : {};
}

export async function streamChat(
  businessId: string,
  question: string,
  handlers: ChatStreamHandlers,
  conversationId?: string,
  signal?: AbortSignal,
): Promise<ChatResponse> {
  const response = await fetch(`${API_URL}/business/${businessId}/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify({
      question,
      conversation_id: conversationId ?? null,
    }),
    signal,
  });
  if (!response.ok) {
    throw new ApiError(response.status, await errorMessage(response));
  }
  if (!response.body) {
    throw new ApiError(502, "The assistant could not finish that answer.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let donePayload: ChatResponse | null = null;

  const apply = (blocks: string[]) => {
    let delta = "";
    const flush = () => {
      if (!delta) return;
      handlers.onDelta(delta);
      delta = "";
    };
    for (const block of blocks) {
      const message = parseSseBlock(block);
      if (!message) continue;
      let payload: unknown;
      try {
        payload = JSON.parse(message.data);
      } catch {
        throw new ApiError(502, "The assistant could not finish that answer.");
      }
      const record = asRecord(payload);
      if (message.event === "delta") {
        if (typeof record.text === "string") delta += record.text;
        continue;
      }
      flush();
      if (message.event === "status" && typeof record.phase === "string") {
        handlers.onStatus(record.phase);
      } else if (message.event === "replace" && typeof record.text === "string") {
        handlers.onReplace(record.text);
      } else if (message.event === "error") {
        const detail = typeof record.detail === "string" ? record.detail : "";
        throw new ApiError(502, detail || "The assistant could not finish that answer.");
      } else if (message.event === "done") {
        donePayload = payload as ChatResponse;
      }
    }
    flush();
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const blocks = buffer.split(/\r?\n\r?\n/);
    buffer = blocks.pop() ?? "";
    apply(blocks);
  }
  buffer += decoder.decode();
  if (buffer.trim()) apply([buffer]);
  if (!donePayload) {
    throw new ApiError(502, "The reply stopped before it finished.");
  }
  return donePayload;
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

export function getHandoffTicket(
  businessId: string,
  ticketId: string,
): Promise<HandoffTicketDetail> {
  return request<HandoffTicketDetail>(
    `/business/${businessId}/handoff-tickets/${ticketId}`,
  );
}

export function attachConversationEmail(
  businessId: string,
  conversationId: string,
  email: string,
): Promise<{ conversation_id: string; email: string; updated: number }> {
  return request(
    `/business/${businessId}/conversations/${conversationId}/contact`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ email }),
    },
  );
}

export function listConversationMessages(
  businessId: string,
  conversationId: string,
): Promise<ConversationMessages> {
  return request<ConversationMessages>(
    `/business/${businessId}/conversations/${conversationId}/messages`,
  );
}

export function closeHandoffTicket(
  businessId: string,
  ticketId: string,
  ownerReply?: string,
): Promise<ClosedTicket> {
  return request<ClosedTicket>(
    `/business/${businessId}/handoff-tickets/${ticketId}/close`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        owner_reply: ownerReply?.trim() ? ownerReply.trim() : null,
      }),
    },
  );
}

export function replyHandoffTicket(
  businessId: string,
  ticketId: string,
  ownerReply: string,
): Promise<HandoffTicket> {
  return request<HandoffTicket>(
    `/business/${businessId}/handoff-tickets/${ticketId}/reply`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ owner_reply: ownerReply }),
    },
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
