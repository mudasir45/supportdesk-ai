"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import {
  ApiError,
  closeHandoffTicket,
  getHandoffTicket,
  listHandoffTickets,
  replyHandoffTicket,
  type HandoffStatus,
  type HandoffTicket,
  type HandoffTicketDetail,
  type TicketMessage,
} from "@/lib/api";
import { formatTimestamp, handoffReasonLabel } from "@/lib/format";

function ticketTitle(ticket: HandoffTicket): string {
  const topic = ticket.topic?.trim();
  if (topic) return topic;
  const question = ticket.question?.trim();
  if (question) return question;
  return handoffReasonLabel(ticket.reason);
}

function ticketMeta(ticket: HandoffTicket): string {
  const count = ticket.count ?? 1;
  const people = count === 1 ? "Asked once" : `Asked ${count} times`;
  const when = formatTimestamp(ticket.last_seen ?? ticket.created_at);
  const parts = [people, when, handoffReasonLabel(ticket.trigger || ticket.reason)];
  if (ticket.contact_email) parts.push(ticket.contact_email);
  return parts.join(" · ");
}

function messageKind(
  message: TicketMessage,
  ownerReply: string | null,
): "customer" | "team" | "assistant" {
  if (message.role === "user") return "customer";
  if (message.role === "owner") return "team";
  const saved = ownerReply?.trim();
  if (saved && message.content.trim() === saved) return "team";
  return "assistant";
}

function TicketMessageBubble({
  message,
  ownerReply,
}: {
  message: TicketMessage;
  ownerReply: string | null;
}) {
  const kind = messageKind(message, ownerReply);
  const label = kind === "customer" ? "Customer" : kind === "team" ? "Team" : "Assistant";
  const time = message.created_at ? formatTimestamp(message.created_at) : "";

  if (kind === "customer") {
    return (
      <li className="flex w-full justify-end">
        <div className="max-w-[min(100%,22rem)] rounded-2xl rounded-br-md bg-[#dfe6ef] px-3.5 py-2.5 text-ink">
          <p className="text-[11px] text-muted">
            {label}
            {time ? ` · ${time}` : ""}
          </p>
          <p className="mt-1 whitespace-pre-wrap text-[15px] leading-6">{message.content}</p>
        </div>
      </li>
    );
  }

  if (kind === "team") {
    return (
      <li className="flex w-full justify-start">
        <div className="max-w-[min(100%,22rem)] rounded-2xl rounded-bl-md bg-accent px-3.5 py-2.5 text-white">
          <p className="text-[11px] text-white/80">
            {label}
            {time ? ` · ${time}` : ""}
          </p>
          <p className="mt-1 whitespace-pre-wrap text-[15px] leading-6">{message.content}</p>
        </div>
      </li>
    );
  }

  return (
    <li className="flex w-full justify-start">
      <div className="max-w-[min(100%,22rem)] rounded-2xl rounded-bl-md border border-line bg-surface px-3.5 py-2.5 text-ink">
        <p className="text-[11px] text-muted">
          {label}
          {time ? ` · ${time}` : ""}
        </p>
        <p className="mt-1 whitespace-pre-wrap text-[15px] leading-6">{message.content}</p>
      </div>
    </li>
  );
}

export function TicketsPanel({ businessId }: { businessId: string }) {
  const [status, setStatus] = useState<HandoffStatus>("open");
  const [tickets, setTickets] = useState<HandoffTicket[]>([]);
  const [loadedKey, setLoadedKey] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const requestKey = `${businessId}:${status}`;
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<HandoffTicketDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [draft, setDraft] = useState("");
  const [saving, setSaving] = useState<"reply" | "resolve" | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const rows = await listHandoffTickets(businessId, status);
      setTickets(rows);
      setLoadedKey(`${businessId}:${status}`);
      setError(null);
      return rows;
    } catch (err) {
      setLoadedKey(`${businessId}:${status}`);
      setError(err instanceof ApiError ? err.message : "Could not load tickets");
      return [] as HandoffTicket[];
    } finally {
      setLoading(false);
    }
  }, [businessId, status]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setSelectedId(null);
    setDetail(null);
    setDraft("");
    setSavedNotice(null);
    listHandoffTickets(businessId, status)
      .then((rows) => {
        if (cancelled) return;
        setTickets(rows);
        setLoadedKey(`${businessId}:${status}`);
        setError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setLoadedKey(`${businessId}:${status}`);
        setError(err instanceof ApiError ? err.message : "Could not load tickets");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [businessId, status]);

  async function openTicket(ticketId: string) {
    if (selectedId === ticketId) {
      setSelectedId(null);
      setDetail(null);
      setDraft("");
      setSavedNotice(null);
      return;
    }
    setSelectedId(ticketId);
    setDetailLoading(true);
    setError(null);
    setSavedNotice(null);
    try {
      const row = await getHandoffTicket(businessId, ticketId);
      setDetail(row);
      setDraft(row.owner_reply ?? "");
      if (row.owner_reply?.trim()) {
        setSavedNotice("Reply already sent to the customer.");
      }
    } catch (err) {
      setSelectedId(null);
      setDetail(null);
      setError(err instanceof ApiError ? err.message : "Could not open the ticket");
    } finally {
      setDetailLoading(false);
    }
  }

  async function saveReply(event: FormEvent) {
    event.preventDefault();
    if (!selectedId || !draft.trim()) return;
    setSaving("reply");
    setError(null);
    setSavedNotice(null);
    try {
      await replyHandoffTicket(businessId, selectedId, draft);
      setSavedNotice("Reply sent. The customer can see it in chat.");
      setSelectedId(null);
      setDetail(null);
      setDraft("");
      setLoading(true);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not send the reply");
    } finally {
      setSaving(null);
    }
  }

  async function resolve() {
    if (!selectedId) return;
    setSaving("resolve");
    setError(null);
    try {
      await closeHandoffTicket(businessId, selectedId, draft);
      setSelectedId(null);
      setDetail(null);
      setDraft("");
      setSavedNotice(null);
      setLoading(true);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not resolve the ticket");
    } finally {
      setSaving(null);
    }
  }

  const savedReply = detail?.owner_reply?.trim() ?? "";
  const draftMatchesSaved = Boolean(savedReply) && draft.trim() === savedReply;
  const canSend =
    saving === null && draft.trim().length > 0 && !draftMatchesSaved;

  return (
    <div className="space-y-4">
      <div className="flex gap-2" role="group" aria-label="Ticket status">
        {(["open", "closed"] as const).map((value) => (
          <button
            key={value}
            type="button"
            aria-pressed={status === value}
            className={`h-10 rounded-full px-3.5 text-sm ${
              status === value
                ? "bg-accent font-medium text-white"
                : "border border-line bg-surface text-ink"
            }`}
            onClick={() => {
              if (value === status) return;
              setStatus(value);
              setTickets([]);
              setLoading(true);
            }}
          >
            {value === "open" ? "Open" : "Closed"}
          </button>
        ))}
      </div>
      <p className="text-sm text-muted">
        Sorted by how often the same question comes up, then by the last time it was asked.
      </p>
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
      {loadedKey !== requestKey || loading ? (
        <p className="text-sm text-muted">Loading tickets…</p>
      ) : null}
      {loadedKey === requestKey && !loading && !error && tickets.length === 0 ? (
        <p className="text-sm text-muted">No {status} tickets.</p>
      ) : null}
      {loadedKey === requestKey && !loading && tickets.length > 0 ? (
        <ul className="divide-y divide-line border border-line bg-surface">
          {tickets.map((ticket) => {
            const open = selectedId === ticket.ticket_id;
            return (
              <li key={ticket.ticket_id} className="text-sm">
                <button
                  type="button"
                  aria-expanded={open}
                  onClick={() => void openTicket(ticket.ticket_id)}
                  className="flex w-full items-start justify-between gap-3 px-4 py-3 text-left hover:bg-paper"
                >
                  <span className="min-w-0">
                    <span className="block font-medium text-ink">{ticketTitle(ticket)}</span>
                    <span className="mt-1 block text-muted">{ticketMeta(ticket)}</span>
                    {ticket.question && ticket.topic ? (
                      <span className="mt-1 block text-muted">{ticket.question}</span>
                    ) : null}
                  </span>
                  <span className="shrink-0 tabular-nums text-xs text-muted">
                    {ticket.count ?? 1}
                  </span>
                </button>
                {open ? (
                  <div className="space-y-4 border-t border-line bg-paper px-4 py-4">
                    {detailLoading || !detail || detail.ticket_id !== ticket.ticket_id ? (
                      <p className="text-muted">Loading conversation…</p>
                    ) : (
                      <>
                        <div className="overflow-hidden rounded-2xl border border-line bg-[#eef2f6]">
                          <div className="border-b border-line bg-surface px-3 py-2 text-xs font-medium text-muted">
                            Conversation
                          </div>
                          <div className="max-h-[28rem] space-y-3 overflow-y-auto px-3 py-4">
                            {detail.messages.length === 0 ? (
                              <p className="text-muted">No messages were saved for this chat.</p>
                            ) : (
                              <ol className="flex flex-col gap-3">
                                {detail.messages.map((message) => (
                                  <TicketMessageBubble
                                    key={message.message_id}
                                    message={message}
                                    ownerReply={detail.owner_reply}
                                  />
                                ))}
                              </ol>
                            )}
                          </div>
                        </div>
                        {status === "open" ? (
                          <form onSubmit={saveReply} className="space-y-3">
                            <label className="block text-sm">
                              Reply to customer
                              <textarea
                                value={draft}
                                onChange={(event) => {
                                  setDraft(event.target.value);
                                  setSavedNotice(null);
                                }}
                                rows={4}
                                placeholder="Write the reply the customer should see in chat."
                                className="mt-1 block w-full resize-y rounded-xl border border-line bg-surface px-3 py-2 text-sm leading-6"
                              />
                            </label>
                            {savedNotice ? (
                              <p role="status" className="text-sm text-ok">
                                {savedNotice}
                              </p>
                            ) : null}
                            <div className="flex flex-wrap gap-2">
                              <button
                                type="submit"
                                disabled={!canSend}
                                className="h-10 rounded-full bg-accent px-3.5 text-sm font-medium text-white disabled:opacity-40"
                              >
                                {saving === "reply"
                                  ? "Sending…"
                                  : draftMatchesSaved
                                    ? "Reply saved"
                                    : "Send reply"}
                              </button>
                              <button
                                type="button"
                                disabled={saving !== null}
                                onClick={() => void resolve()}
                                className="h-10 rounded-full border border-line bg-surface px-3.5 text-sm disabled:opacity-40"
                              >
                                {saving === "resolve" ? "Resolving…" : "Mark resolved"}
                              </button>
                            </div>
                          </form>
                        ) : null}
                      </>
                    )}
                  </div>
                ) : null}
              </li>
            );
          })}
        </ul>
      ) : null}
    </div>
  );
}
