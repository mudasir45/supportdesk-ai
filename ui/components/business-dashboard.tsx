"use client";

import Link from "next/link";
import { use, useEffect, useState } from "react";
import { ApiError, listBusinesses } from "@/lib/api";
import { DocumentsPanel } from "@/components/documents-panel";
import { EmbedPanel } from "@/components/embed-panel";
import { TicketsPanel } from "@/components/tickets-panel";

type Tab = "documents" | "tickets" | "embed";

const tabs: { id: Tab; label: string }[] = [
  { id: "documents", label: "Documents" },
  { id: "tickets", label: "Tickets" },
  { id: "embed", label: "Embed" },
];

export function BusinessDashboard({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [name, setName] = useState<string | null>(null);
  const [missing, setMissing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<Tab>("documents");

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    setMissing(false);
    listBusinesses()
      .then((businesses) => {
        if (cancelled) return;
        const match = businesses.find((business) => business.id === id);
        setName(match?.name ?? null);
        setMissing(!match);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof ApiError ? err.message : "Could not load this business");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [id]);

  if (loading) return <p className="text-sm text-muted">Loading business…</p>;
  if (error) {
    return (
      <p role="alert" className="text-sm text-danger">
        {error}
      </p>
    );
  }
  if (missing) {
    return (
      <div className="space-y-3">
        <p className="text-sm">This business was not found.</p>
        <Link href="/businesses" className="text-sm text-accent">
          Back to businesses
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm text-muted">Business</p>
          <h1 className="text-2xl font-semibold">{name}</h1>
        </div>
        <Link href={`/chat?business=${id}`} className="text-sm text-accent">
          Open customer chat
        </Link>
      </div>
      <div role="tablist" aria-label="Business sections" className="flex gap-4 border-b border-line">
        {tabs.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={tab === item.id}
            className={`-mb-px border-b-2 px-1 py-2 text-sm ${
              tab === item.id ? "border-accent text-ink" : "border-transparent text-muted"
            }`}
            onClick={() => setTab(item.id)}
          >
            {item.label}
          </button>
        ))}
      </div>
      {tab === "documents" ? <DocumentsPanel businessId={id} /> : null}
      {tab === "tickets" ? <TicketsPanel businessId={id} /> : null}
      {tab === "embed" ? <EmbedPanel businessId={id} /> : null}
    </div>
  );
}
