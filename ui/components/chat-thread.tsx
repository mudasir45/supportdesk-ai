"use client";

import { FormEvent, useEffect, useState } from "react";
import { ThumbsDown, ThumbsUp } from "lucide-react";
import {
  ApiError,
  sendChat,
  sendFeedback,
  type ChatMode,
  type ChatSource,
  type FeedbackRating,
} from "@/lib/api";

type Turn = {
  role: "user" | "assistant";
  content: string;
  messageId?: string;
  mode?: ChatMode;
  sources?: ChatSource[];
  handoffCreated?: boolean;
  ticketId?: string | null;
  feedback?: FeedbackRating;
};

type SavedThread = {
  conversationId: string;
  turns: Turn[];
};

function storageKey(businessId: string): string {
  return `supportdesk.conversation.${businessId}`;
}

function isTurn(value: unknown): value is Turn {
  if (!value || typeof value !== "object") return false;
  const turn = value as Turn;
  return (
    (turn.role === "user" || turn.role === "assistant") &&
    typeof turn.content === "string"
  );
}

function readSaved(businessId: string): SavedThread | null {
  const raw = sessionStorage.getItem(storageKey(businessId));
  if (!raw) return null;
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object") return null;
    const saved = parsed as SavedThread;
    if (typeof saved.conversationId !== "string" || !Array.isArray(saved.turns)) {
      return null;
    }
    if (!saved.turns.every(isTurn)) return null;
    return saved;
  } catch {
    return null;
  }
}

export function ChatThread({
  businessId,
  compact = false,
}: {
  businessId: string;
  compact?: boolean;
}) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [loadedFor, setLoadedFor] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pendingFeedback, setPendingFeedback] = useState<string | null>(null);

  useEffect(() => {
    const saved = readSaved(businessId);
    setTurns(saved?.turns ?? []);
    setConversationId(saved?.conversationId);
    setLoadedFor(businessId);
    setError(null);
    setDraft("");
  }, [businessId]);

  useEffect(() => {
    if (loadedFor !== businessId || !conversationId) return;
    const saved: SavedThread = { conversationId, turns };
    sessionStorage.setItem(storageKey(businessId), JSON.stringify(saved));
  }, [businessId, conversationId, loadedFor, turns]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const question = draft.trim();
    if (!question || sending) return;
    setDraft("");
    setError(null);
    setTurns((current) => [...current, { role: "user", content: question }]);
    setSending(true);
    try {
      const result = await sendChat(businessId, question, conversationId);
      setConversationId(result.conversation_id);
      setTurns((current) => [
        ...current,
        {
          role: "assistant",
          content: result.answer,
          messageId: result.message_id,
          mode: result.mode,
          sources: result.sources,
          handoffCreated: result.handoff_created,
          ticketId: result.ticket_id,
        },
      ]);
    } catch (err) {
      if (err instanceof ApiError && err.status === 404 && conversationId) {
        sessionStorage.removeItem(storageKey(businessId));
        setConversationId(undefined);
        setError("That conversation is no longer available. Send the question again.");
      } else {
        setError(err instanceof ApiError ? err.message : "Could not send the question");
      }
    } finally {
      setSending(false);
    }
  }

  async function rate(messageId: string, rating: FeedbackRating) {
    setPendingFeedback(messageId);
    setError(null);
    try {
      const result = await sendFeedback(businessId, messageId, rating);
      setTurns((current) =>
        current.map((turn) =>
          turn.messageId === messageId ? { ...turn, feedback: result.feedback } : turn,
        ),
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save feedback");
    } finally {
      setPendingFeedback(null);
    }
  }

  return (
    <div
      className={
        compact
          ? "flex h-full min-h-0 flex-col bg-surface"
          : "flex min-h-[32rem] flex-col border border-line bg-surface"
      }
    >
      <div className="flex-1 space-y-4 overflow-y-auto px-4 py-4">
        {turns.length === 0 ? (
          <p className="text-sm text-muted">Ask a question about this business&apos;s documents.</p>
        ) : null}
        {turns.map((turn, index) =>
          turn.role === "user" ? (
            <p key={`${turn.role}-${index}`} className="text-sm font-semibold">
              {turn.content}
            </p>
          ) : (
            <div key={turn.messageId ?? index} className="space-y-2 text-sm">
              <p className="whitespace-pre-wrap">{turn.content}</p>
              {turn.mode === "out_of_scope" ? (
                <p className="text-xs text-muted">This is outside what this assistant covers.</p>
              ) : null}
              {turn.mode === "partial" ? (
                <p className="text-xs text-muted">Part of this is not in the documents.</p>
              ) : null}
              {turn.mode === "handoff" ? (
                <div className="border border-notice-line bg-notice px-3 py-2 text-notice-ink">
                  <p className="font-semibold">
                    {turn.handoffCreated ? "Handoff ticket created" : "Already with the team"}
                  </p>
                  <p>
                    {turn.ticketId ? (
                      <>
                        This question was passed to a person. Ticket{" "}
                        <span className="font-mono">{turn.ticketId}</span>
                      </>
                    ) : (
                      "This question was passed to a person."
                    )}
                  </p>
                </div>
              ) : null}
              {turn.sources && turn.sources.length > 0 ? (
                <details className="text-muted">
                  <summary className="cursor-pointer">Sources</summary>
                  <ul className="mt-1 space-y-1">
                    {turn.sources.map((source) => (
                      <li key={source.chunk_id}>
                        {source.filename || "Document"} · chunk {source.chunk_index} · similarity{" "}
                        {source.similarity.toFixed(4)}
                      </li>
                    ))}
                  </ul>
                </details>
              ) : null}
              {turn.messageId ? (
                <div className="flex gap-2">
                  <button
                    type="button"
                    className="inline-flex items-center gap-1 border border-line px-2 py-1 text-xs disabled:opacity-50"
                    disabled={pendingFeedback === turn.messageId || Boolean(turn.feedback)}
                    onClick={() => rate(turn.messageId!, "helpful")}
                  >
                    <ThumbsUp size={14} aria-hidden="true" />
                    Helpful
                  </button>
                  <button
                    type="button"
                    className="inline-flex items-center gap-1 border border-line px-2 py-1 text-xs disabled:opacity-50"
                    disabled={pendingFeedback === turn.messageId || Boolean(turn.feedback)}
                    onClick={() => rate(turn.messageId!, "not_helpful")}
                  >
                    <ThumbsDown size={14} aria-hidden="true" />
                    Not helpful
                  </button>
                  {turn.feedback ? (
                    <span className="self-center text-xs text-muted">
                      Recorded as {turn.feedback === "helpful" ? "helpful" : "not helpful"}
                    </span>
                  ) : null}
                </div>
              ) : null}
            </div>
          ),
        )}
        {sending ? <p className="text-sm text-muted">Looking through the documents…</p> : null}
      </div>
      <form onSubmit={onSubmit} className="flex gap-2 border-t border-line p-3">
        <label className="sr-only" htmlFor={`question-${businessId}`}>
          Question
        </label>
        <input
          id={`question-${businessId}`}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          className="min-w-0 flex-1 border border-line bg-surface px-3 py-2 text-sm"
          placeholder="Ask a question"
          disabled={sending}
        />
        <button
          type="submit"
          disabled={sending || draft.trim().length === 0}
          className="bg-accent px-3 py-2 text-sm text-white disabled:opacity-50"
        >
          Send
        </button>
      </form>
      {error ? (
        <p role="alert" className="px-3 pb-3 text-sm text-danger">
          {error}
        </p>
      ) : null}
    </div>
  );
}
