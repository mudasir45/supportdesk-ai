"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useEffect, useState } from "react";
import { ApiError, listBusinesses } from "@/lib/api";
import { BusinessSettings } from "@/components/business-settings";
import { DocumentsPanel } from "@/components/documents-panel";
import { EmbedPanel } from "@/components/embed-panel";
import { TicketsPanel } from "@/components/tickets-panel";

type Tab = "documents" | "tickets" | "embed" | "settings";

const tabs: { id: Tab; label: string }[] = [
  { id: "documents", label: "Documents" },
  { id: "tickets", label: "Tickets" },
  { id: "embed", label: "Embed" },
  { id: "settings", label: "Settings" },
];

export function BusinessDashboard({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const [loaded, setLoaded] = useState<{
    id: string;
    name: string | null;
    missing: boolean;
    error: string | null;
  } | null>(null);
  const [tab, setTab] = useState<Tab>("documents");

  useEffect(() => {
    let cancelled = false;
    listBusinesses()
      .then((businesses) => {
        if (cancelled) return;
        const match = businesses.find((business) => business.id === id);
        setLoaded({ id, name: match?.name ?? null, missing: !match, error: null });
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setLoaded({
          id,
          name: null,
          missing: false,
          error: err instanceof ApiError ? err.message : "Could not load this business",
        });
      });
    return () => {
      cancelled = true;
    };
  }, [id]);

  const current = loaded?.id === id ? loaded : null;
  if (!current) return <p className="text-sm text-muted">Loading business…</p>;
  if (current.error) {
    return (
      <p role="alert" className="text-sm text-danger">
        {current.error}
      </p>
    );
  }
  if (current.missing) {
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
          <Link href="/businesses" className="text-sm text-muted hover:text-ink">
            Businesses
          </Link>
          <h1 className="mt-1 font-display text-3xl font-medium tracking-[-0.02em]">
            {current.name}
          </h1>
        </div>
        <Link
          href={`/chat?business=${id}`}
          className="inline-flex h-10 items-center rounded-full bg-accent px-3.5 text-sm font-medium text-white"
        >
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
      {tab === "settings" ? (
        <BusinessSettings
          businessId={id}
          onRenamed={(name) =>
            setLoaded({ id, name, missing: false, error: null })
          }
          onDeleted={() => router.push("/businesses")}
        />
      ) : null}
    </div>
  );
}
