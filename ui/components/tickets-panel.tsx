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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [closingId, setClosingId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setTickets(await listHandoffTickets(businessId, status));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load tickets");
    } finally {
      setLoading(false);
    }
  }, [businessId, status]);

  useEffect(() => {
    void load();
  }, [load]);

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
      {loading ? <p className="text-sm text-muted">Loading tickets…</p> : null}
      {!loading && !error && tickets.length === 0 ? (
        <p className="text-sm text-muted">No {status} tickets.</p>
      ) : null}
      {tickets.length > 0 ? (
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
