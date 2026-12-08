import {
  ApiError,
  listConversationMessages,
  sendFeedback,
  streamChat,
  type ChatMode,
  type ChatResponse,
  type FeedbackRating,
  type TicketMessage,
} from "@/lib/api";

const MODES = new Set<ChatMode>([
  "conversation",
  "out_of_scope",
  "grounded",
  "partial",
  "handoff",
  "clarify",
]);

export type NormalizedSource = {
  chunk_id: string;
  document_id: string;
  filename: string;
  chunk_index: number;
  similarity: number | null;
  page_number: number | null;
  section_path: string | null;
};

export type ChatTurn = {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  messageId?: string;
  mode?: ChatMode;
  sources?: NormalizedSource[];
  handoffCreated?: boolean;
  ticketCreated?: boolean;
  ticketTopic?: string | null;
  ticketNote?: string | null;
  showNote?: boolean;
  offerEmail?: boolean;
  hasEmail?: boolean;
  contactSaved?: boolean;
  noteDismissed?: boolean;
  feedback?: FeedbackRating;
  streaming?: boolean;
  pending?: string | null;
  fromTeam?: boolean;
};

export type ChatErrorKind = "retry" | null;

export type Thread = {
  generation: number;
  conversationId?: string;
  turns: ChatTurn[];
  sending: boolean;
  error: string | null;
  failedQuestion: string | null;
  errorKind: ChatErrorKind;
};

const memory = new Map<string, Thread>();
const published = new Map<string, Thread>();
const listeners = new Map<string, Set<() => void>>();
const inflight = new Map<string, AbortController>();

const PHASE_COPY: Record<string, string> = {
  routing: "Reading your question",
  searching: "Looking through the documents",
  writing: "Writing the answer",
};

const SERVER_THREAD: Thread = {
  generation: 0,
  turns: [],
  sending: false,
  error: null,
  failedQuestion: null,
  errorKind: null,
};

function emptyThread(): Thread {
  return {
    generation: 0,
    turns: [],
    sending: false,
    error: null,
    failedQuestion: null,
    errorKind: null,
  };
}

function storageKey(businessId: string): string {
  return `supportdesk.conversation.${businessId}`;
}

function uid(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `turn-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function cloneThread(thread: Thread): Thread {
  return {
    ...thread,
    turns: thread.turns.map((turn) => ({
      ...turn,
      sources: turn.sources?.map((source) => ({ ...source })),
    })),
  };
}

function asMode(value: unknown): ChatMode | undefined {
  return typeof value === "string" && MODES.has(value as ChatMode)
    ? (value as ChatMode)
    : undefined;
}

function asFeedback(value: unknown): FeedbackRating | undefined {
  return value === "helpful" || value === "not_helpful" ? value : undefined;
}

export function normalizeSource(value: unknown): NormalizedSource | null {
  if (!value || typeof value !== "object") return null;
  const raw = value as Record<string, unknown>;
  const chunkId = typeof raw.chunk_id === "string" ? raw.chunk_id : "";
  const documentId = typeof raw.document_id === "string" ? raw.document_id : "";
  if (!chunkId && !documentId) return null;
  const chunkIndex =
    typeof raw.chunk_index === "number" && Number.isFinite(raw.chunk_index)
      ? raw.chunk_index
      : 0;
  const similarity =
    typeof raw.similarity === "number" && Number.isFinite(raw.similarity)
      ? raw.similarity
      : null;
  const filename =
    (typeof raw.display_title === "string" && raw.display_title.trim()) ||
    (typeof raw.filename === "string" && raw.filename.trim()) ||
    "Untitled";
  const page = raw.page_number;
  const pageNumber = typeof page === "number" && Number.isFinite(page) ? page : null;
  const section =
    typeof raw.section_path === "string" && raw.section_path.trim().length > 0
      ? raw.section_path.trim()
      : null;
  return {
    chunk_id: chunkId || documentId,
    document_id: documentId,
    filename,
    chunk_index: chunkIndex,
    similarity,
    page_number: pageNumber,
    section_path: section,
  };
}

function normalizeTurn(value: unknown): ChatTurn | null {
  if (!value || typeof value !== "object") return null;
  const raw = value as Record<string, unknown>;
  if (raw.role !== "user" && raw.role !== "assistant") return null;
  if (typeof raw.content !== "string") return null;
  const sources = Array.isArray(raw.sources)
    ? raw.sources.flatMap((item) => {
        const source = normalizeSource(item);
        return source ? [source] : [];
      })
    : undefined;
  return {
    id: typeof raw.id === "string" && raw.id ? raw.id : uid(),
    role: raw.role,
    content: raw.content,
    createdAt: typeof raw.createdAt === "string" ? raw.createdAt : "",
    messageId: typeof raw.messageId === "string" ? raw.messageId : undefined,
    mode: asMode(raw.mode),
    sources,
    handoffCreated: raw.handoffCreated === true,
    ticketCreated: raw.ticketCreated === true,
    ticketTopic: typeof raw.ticketTopic === "string" && raw.ticketTopic.trim()
      ? raw.ticketTopic.trim()
      : null,
    ticketNote: typeof raw.ticketNote === "string" && raw.ticketNote.trim()
      ? raw.ticketNote.trim()
      : null,
    showNote: raw.showNote === true,
    offerEmail: raw.offerEmail === true,
    hasEmail: raw.hasEmail === true,
    contactSaved: raw.contactSaved === true || raw.hasEmail === true,
    noteDismissed: raw.noteDismissed === true,
    feedback: asFeedback(raw.feedback),
  };
}

function readStorage(businessId: string): Thread | null {
  if (typeof window === "undefined") return null;
  try {
    const key = storageKey(businessId);
    const raw = localStorage.getItem(key) ?? sessionStorage.getItem(key);
    if (!raw) return null;
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object") return null;
    const saved = parsed as { conversationId?: unknown; turns?: unknown };
    if (!Array.isArray(saved.turns)) return null;
    const turns = saved.turns.flatMap((item) => {
      const turn = normalizeTurn(item);
      return turn ? [turn] : [];
    });
    const conversationId =
      typeof saved.conversationId === "string" && saved.conversationId
        ? saved.conversationId
        : undefined;
    return { ...emptyThread(), conversationId, turns };
  } catch {
    return null;
  }
}

function writeStorage(businessId: string, thread: Thread): void {
  if (typeof window === "undefined") return;
  try {
    const payload = {
      conversationId: thread.conversationId,
      turns: thread.turns
        .filter((turn) => !turn.streaming)
        .map(({ streaming: _streaming, pending: _pending, ...turn }) => turn),
    };
    localStorage.setItem(storageKey(businessId), JSON.stringify(payload));
  } catch {
    // Session storage can be unavailable. The conversation still works in memory.
  }
}

function load(businessId: string): Thread {
  const existing = memory.get(businessId);
  if (existing) return existing;
  const thread = readStorage(businessId) ?? emptyThread();
  memory.set(businessId, thread);
  published.set(businessId, cloneThread(thread));
  return thread;
}

function notify(businessId: string): void {
  listeners.get(businessId)?.forEach((listener) => listener());
}

function commit(businessId: string, recipe: (thread: Thread) => Thread): void {
  const current = load(businessId);
  const next = recipe(current);
  if (next === current) return;
  memory.set(businessId, next);
  published.set(businessId, cloneThread(next));
  writeStorage(businessId, next);
  notify(businessId);
}

export function subscribe(businessId: string, listener: () => void): () => void {
  let group = listeners.get(businessId);
  if (!group) {
    group = new Set();
    listeners.set(businessId, group);
  }
  group.add(listener);
  return () => {
    group.delete(listener);
  };
}

export function getThreadSnapshot(businessId: string): Thread {
  load(businessId);
  return published.get(businessId) ?? SERVER_THREAD;
}

export function getServerThreadSnapshot(): Thread {
  return SERVER_THREAD;
}

export function peekThread(businessId: string): Thread {
  return getThreadSnapshot(businessId);
}

function createUserTurn(content: string): ChatTurn {
  return {
    id: uid(),
    role: "user",
    content,
    createdAt: new Date().toISOString(),
  };
}

function createPendingTurn(): ChatTurn {
  return {
    id: uid(),
    role: "assistant",
    content: "",
    createdAt: new Date().toISOString(),
    streaming: true,
    pending: PHASE_COPY.routing,
  };
}

function patchTurn(thread: Thread, turnId: string, patch: Partial<ChatTurn>): Thread {
  return {
    ...thread,
    turns: thread.turns.map((turn) => (turn.id === turnId ? { ...turn, ...patch } : turn)),
  };
}

function createAssistantTurn(result: ChatResponse): ChatTurn {
  const sources = Array.isArray(result.sources)
    ? result.sources.flatMap((item) => {
        const source = normalizeSource(item);
        return source ? [source] : [];
      })
    : [];
  const messageId = typeof result.message_id === "string" ? result.message_id : undefined;
  return {
    id: messageId || uid(),
    role: "assistant",
    content: typeof result.answer === "string" ? result.answer : "",
    createdAt: new Date().toISOString(),
    messageId,
    mode: asMode(result.mode),
    sources,
    handoffCreated: result.handoff_created === true,
    ticketCreated: result.ticket_created === true || result.handoff_created === true,
    ticketTopic:
      typeof result.ticket_topic === "string" && result.ticket_topic.trim()
        ? result.ticket_topic.trim()
        : null,
    ticketNote:
      typeof result.ticket_note === "string" && result.ticket_note.trim()
        ? result.ticket_note.trim()
        : null,
    showNote: result.show_note === true,
    offerEmail: result.offer_email === true,
    hasEmail: result.has_email === true,
    contactSaved: result.has_email === true,
  };
}

function describeChatError(
  err: unknown,
  hadConversation: boolean,
): { message: string; clearConversation: boolean } {
  if (err instanceof ApiError) {
    if (err.status === 404 && hadConversation) {
      return {
        message: "That conversation is no longer available. The next message starts a new one.",
        clearConversation: true,
      };
    }
    if (err.status === 404) {
      return { message: "That business could not be found.", clearConversation: false };
    }
    if (err.status >= 500) {
      return {
        message: "The assistant could not finish that answer. Try again.",
        clearConversation: false,
      };
    }
    if (err.message && err.message !== "Request failed") {
      return { message: err.message, clearConversation: false };
    }
  }
  if (err instanceof TypeError) {
    return {
      message: "Could not reach the server. Check your connection and try again.",
      clearConversation: false,
    };
  }
  return { message: "Could not send that message. Try again.", clearConversation: false };
}

export async function sendMessage(
  businessId: string,
  question: string,
  retry = false,
): Promise<void> {
  const trimmed = question.trim();
  if (!trimmed) return;
  const current = load(businessId);
  if (current.sending) return;
  const generation = current.generation;
  const conversationId = current.conversationId;

  const pending = createPendingTurn();
  if (retry) {
    commit(businessId, (thread) => ({
      ...thread,
      sending: true,
      error: null,
      turns: [...thread.turns.filter((turn) => !turn.streaming), pending],
    }));
  } else {
    commit(businessId, (thread) => ({
      ...thread,
      sending: true,
      error: null,
      failedQuestion: null,
      errorKind: null,
      turns: [...thread.turns, createUserTurn(trimmed), pending],
    }));
  }

  inflight.get(businessId)?.abort();
  const controller = new AbortController();
  inflight.set(businessId, controller);

  try {
    const result = await streamChat(
      businessId,
      trimmed,
      {
        onStatus: (phase) => {
          commit(businessId, (thread) => {
            if (thread.generation !== generation) return thread;
            const current = thread.turns.find((turn) => turn.id === pending.id);
            if (current && current.content.length > 0) return thread;
            return patchTurn(thread, pending.id, { pending: PHASE_COPY[phase] ?? current?.pending });
          });
        },
        onDelta: (text) => {
          commit(businessId, (thread) => {
            if (thread.generation !== generation) return thread;
            const current = thread.turns.find((turn) => turn.id === pending.id);
            if (!current) return thread;
            return patchTurn(thread, pending.id, {
              content: current.content + text,
              pending: null,
            });
          });
        },
        onReplace: (text) => {
          commit(businessId, (thread) => {
            if (thread.generation !== generation) return thread;
            return patchTurn(thread, pending.id, { content: text, pending: null });
          });
        },
      },
      conversationId,
      controller.signal,
    );
    if (inflight.get(businessId) === controller) inflight.delete(businessId);
    commit(businessId, (thread) => {
      if (thread.generation !== generation) return thread;
      const nextConversationId =
        typeof result.conversation_id === "string" && result.conversation_id
          ? result.conversation_id
          : thread.conversationId;
      const finished = createAssistantTurn(result);
      return {
        ...thread,
        sending: false,
        error: null,
        failedQuestion: null,
        errorKind: null,
        conversationId: nextConversationId,
        turns: thread.turns.map((turn) => (turn.id === pending.id ? { ...finished, id: pending.id } : turn)),
      };
    });
  } catch (err) {
    if (inflight.get(businessId) === controller) inflight.delete(businessId);
    if (err instanceof DOMException && err.name === "AbortError") return;
    const described = describeChatError(err, Boolean(conversationId));
    commit(businessId, (thread) => {
      if (thread.generation !== generation) return thread;
      return {
        ...thread,
        sending: false,
        conversationId: described.clearConversation ? undefined : thread.conversationId,
        turns: thread.turns.filter((turn) => turn.id !== pending.id),
        error: described.message,
        failedQuestion: trimmed,
        errorKind: "retry",
      };
    });
  }
}

export function retryMessage(businessId: string): void {
  const thread = load(businessId);
  if (!thread.failedQuestion || thread.sending) return;
  void sendMessage(businessId, thread.failedQuestion, true);
}

export async function rateMessage(
  businessId: string,
  messageId: string,
  rating: FeedbackRating,
): Promise<void> {
  const result = await sendFeedback(businessId, messageId, rating);
  commit(businessId, (thread) => ({
    ...thread,
    turns: thread.turns.map((turn) =>
      turn.messageId === messageId ? { ...turn, feedback: result.feedback } : turn,
    ),
  }));
}

export function dismissNote(businessId: string, turnId: string): void {
  commit(businessId, (thread) => ({
    ...thread,
    turns: thread.turns.map((turn) =>
      turn.id === turnId ? { ...turn, noteDismissed: true } : turn,
    ),
  }));
}

export function markContactSaved(businessId: string, turnId: string): void {
  commit(businessId, (thread) => ({
    ...thread,
    turns: thread.turns.map((turn) =>
      turn.id === turnId || turn.ticketTopic || turn.ticketCreated
        ? { ...turn, contactSaved: true }
        : turn,
    ),
  }));
}

export function startNewChat(businessId: string): void {
  inflight.get(businessId)?.abort();
  inflight.delete(businessId);
  commit(businessId, (thread) => ({
    ...emptyThread(),
    generation: thread.generation + 1,
  }));
}

function turnFromServerMessage(message: TicketMessage): ChatTurn | null {
  if (message.role === "system") return null;
  if (message.role === "user") {
    return {
      id: message.message_id,
      role: "user",
      content: message.content,
      createdAt: message.created_at ?? "",
      messageId: message.message_id,
    };
  }
  return {
    id: message.message_id,
    role: "assistant",
    content: message.content,
    createdAt: message.created_at ?? "",
    messageId: message.message_id,
    fromTeam: message.role === "owner",
  };
}

export async function syncConversation(businessId: string): Promise<void> {
  const current = load(businessId);
  const conversationId = current.conversationId;
  if (!conversationId || current.sending) return;
  const generation = current.generation;

  try {
    const payload = await listConversationMessages(businessId, conversationId);
    commit(businessId, (thread) => {
      if (thread.generation !== generation || thread.conversationId !== conversationId) {
        return thread;
      }
      if (thread.sending) return thread;

      const known = new Map<string, ChatTurn>();
      for (const turn of thread.turns) {
        if (turn.streaming) continue;
        const key = turn.messageId || turn.id;
        known.set(key, turn);
      }

      const next: ChatTurn[] = [];
      for (const message of payload.messages) {
        const mapped = turnFromServerMessage(message);
        if (!mapped) continue;
        const existing = known.get(message.message_id);
        if (existing) {
          next.push({
            ...existing,
            content: mapped.content || existing.content,
            createdAt: mapped.createdAt || existing.createdAt,
            fromTeam: mapped.fromTeam || existing.fromTeam,
            messageId: message.message_id,
          });
        } else {
          next.push(mapped);
        }
      }

      const same =
        next.length === thread.turns.filter((turn) => !turn.streaming).length &&
        next.every((turn, index) => {
          const previous = thread.turns.filter((item) => !item.streaming)[index];
          return (
            previous &&
            previous.messageId === turn.messageId &&
            previous.content === turn.content &&
            Boolean(previous.fromTeam) === Boolean(turn.fromTeam)
          );
        });
      if (same) return thread;
      return { ...thread, turns: next };
    });
  } catch {
    // Keep the local thread if the sync request fails.
  }
}
