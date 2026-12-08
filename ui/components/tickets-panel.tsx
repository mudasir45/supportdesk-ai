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
} from "@/lib/api";
import { formatTimestamp, handoffReasonLabel } from "@/lib/format";

function ticketTitle(ticket: HandoffTicket): string {
  const question = ticket.question?.trim();
  if (question) return question;
  return handoffReasonLabel(ticket.reason);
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
      return;
    }
    setSelectedId(ticketId);
    setDetailLoading(true);
    setError(null);
    try {
      const row = await getHandoffTicket(businessId, ticketId);
      setDetail(row);
      setDraft(row.owner_reply ?? "");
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
    try {
      const updated = await replyHandoffTicket(businessId, selectedId, draft);
      const refreshed = await getHandoffTicket(businessId, selectedId);
      setDetail(refreshed);
      setDraft(refreshed.owner_reply ?? draft);
      setTickets((rows) =>
        rows.map((ticket) => (ticket.ticket_id === updated.ticket_id ? { ...ticket, ...updated } : ticket)),
      );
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
      setLoading(true);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not resolve the ticket");
    } finally {
      setSaving(null);
    }
  }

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
        Open a ticket to read the chat, leave a reply note, and mark it resolved.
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
                    <span className="mt-1 block text-muted">
                      {handoffReasonLabel(ticket.reason)}
                      {ticket.summary ? ` · ${ticket.summary}` : ""}
                    </span>
                  </span>
                  <span className="shrink-0 text-xs text-muted">
                    {formatTimestamp(ticket.created_at)}
                  </span>
                </button>
                {open ? (
                  <div className="space-y-4 border-t border-line bg-paper px-4 py-4">
                    {detailLoading || !detail || detail.ticket_id !== ticket.ticket_id ? (
                      <p className="text-muted">Loading conversation…</p>
                    ) : (
                      <>
                        <div className="space-y-3">
                          <p className="text-xs font-medium text-muted">Conversation</p>
                          {detail.messages.length === 0 ? (
                            <p className="text-muted">No messages were saved for this chat.</p>
                          ) : (
                            <ol className="space-y-3">
                              {detail.messages.map((message) => {
                                const customer = message.role === "user";
                                const team = message.role === "owner";
                                const label = customer ? "Customer" : team ? "Team" : "Assistant";
                                return (
                                  <li
                                    key={message.message_id}
                                    className={`flex ${customer ? "justify-end" : "justify-start"}`}
                                  >
                                    <div
                                      className={`max-w-[min(100%,28rem)] rounded-2xl px-3.5 py-2.5 ${
                                        customer
                                          ? "user-bubble rounded-br-md"
                                          : team
                                            ? "rounded-bl-md bg-accent text-white"
                                            : "rounded-bl-md border border-line bg-surface"
                                      }`}
                                    >
                                      <p
                                        className={`text-xs ${
                                          team ? "text-white/80" : "text-muted"
                                        }`}
                                      >
                                        {label}
                                        {message.created_at
                                          ? ` · ${formatTimestamp(message.created_at)}`
                                          : ""}
                                      </p>
                                      <p className="mt-1 whitespace-pre-wrap leading-6">
                                        {message.content}
                                      </p>
                                    </div>
                                  </li>
                                );
                              })}
                            </ol>
                          )}
                        </div>
                        {status === "open" ? (
                          <form onSubmit={saveReply} className="space-y-3">
                            <label className="block text-sm">
                              Reply to customer
                              <textarea
                                value={draft}
                                onChange={(event) => setDraft(event.target.value)}
                                rows={4}
                                placeholder="Write the reply the customer should see in chat."
                                className="mt-1 block w-full resize-y rounded-xl border border-line bg-surface px-3 py-2 text-sm leading-6"
                              />
                            </label>
                            <div className="flex flex-wrap gap-2">
                              <button
                                type="submit"
                                disabled={saving !== null || draft.trim().length === 0}
                                className="h-10 rounded-full bg-accent px-3.5 text-sm font-medium text-white disabled:opacity-40"
                              >
                                {saving === "reply" ? "Sending…" : "Send reply"}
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
