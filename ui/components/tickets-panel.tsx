"use client";

import { useCallback, useEffect, useState } from "react";
import {
  ApiError,
  closeHandoffTicket,
  listHandoffTickets,
  type HandoffStatus,
  type HandoffTicket,
} from "@/lib/api";
import { formatTimestamp, handoffReasonLabel } from "@/lib/format";

export function TicketsPanel({ businessId }: { businessId: string }) {
  const [status, setStatus] = useState<HandoffStatus>("open");
  const [tickets, setTickets] = useState<HandoffTicket[]>([]);
  const [loadedKey, setLoadedKey] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const requestKey = `${businessId}:${status}`;
  const [error, setError] = useState<string | null>(null);
  const [closingId, setClosingId] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const rows = await listHandoffTickets(businessId, status);
      setTickets(rows);
      setLoadedKey(`${businessId}:${status}`);
      setError(null);
    } catch (err) {
      setLoadedKey(`${businessId}:${status}`);
      setError(err instanceof ApiError ? err.message : "Could not load tickets");
    } finally {
      setLoading(false);
    }
  }, [businessId, status]);

  useEffect(() => {
    let cancelled = false;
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

  async function close(ticketId: string) {
    setClosingId(ticketId);
    setError(null);
    try {
      await closeHandoffTicket(businessId, ticketId);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not close the ticket");
    } finally {
      setClosingId(null);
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
            className={`border px-3 py-1.5 text-sm ${
              status === value ? "border-accent bg-accent text-white" : "border-line bg-surface"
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
          {tickets.map((ticket) => (
            <li key={ticket.ticket_id} className="space-y-2 px-4 py-3 text-sm">
              <div className="flex flex-wrap items-baseline justify-between gap-3">
                <p className="font-semibold">{handoffReasonLabel(ticket.reason)}</p>
                <p className="text-muted">{formatTimestamp(ticket.created_at)}</p>
              </div>
              <p>
                Conversation{" "}
                <span className="font-mono text-xs break-all">{ticket.conversation_id}</span>
              </p>
              <p className="font-mono text-xs text-muted break-all">Ticket {ticket.ticket_id}</p>
              {status === "open" ? (
                <button
                  type="button"
                  className="border border-line px-2 py-1 text-xs"
                  disabled={closingId === ticket.ticket_id}
                  onClick={() => close(ticket.ticket_id)}
                >
                  {closingId === ticket.ticket_id ? "Closing…" : "Close"}
                </button>
              ) : null}
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
