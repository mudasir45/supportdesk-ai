"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { ApiError, listBusinesses, type Business } from "@/lib/api";
import { ChatThread } from "@/components/chat-thread";

export function ChatPage() {
  const searchParams = useSearchParams();
  const requested = searchParams.get("business");
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [businessId, setBusinessId] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    listBusinesses()
      .then((rows) => {
        if (cancelled) return;
        setBusinesses(rows);
        const match = rows.find((business) => business.id === requested);
        setBusinessId(match?.id ?? rows[0]?.id ?? "");
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof ApiError ? err.message : "Could not load businesses");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [requested]);

  return (
    <div className="max-w-3xl space-y-5">
      <div>
        <h1 className="text-2xl font-semibold">Customer chat</h1>
        <p className="mt-1 text-sm text-muted">
          Answers come from the selected business&apos;s documents.
        </p>
      </div>
      {loading ? <p className="text-sm text-muted">Loading businesses…</p> : null}
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
      {!loading && !error && businesses.length === 0 ? (
        <p className="text-sm">
          No businesses yet.{" "}
          <Link href="/businesses" className="text-accent">
            Create one
          </Link>
          .
        </p>
      ) : null}
      {businesses.length > 0 ? (
        <>
          <label className="block text-sm">
            Business
            <select
              value={businessId}
              onChange={(event) => setBusinessId(event.target.value)}
              className="mt-1 block w-full border border-line bg-surface px-3 py-2"
            >
              {businesses.map((business) => (
                <option key={business.id} value={business.id}>
                  {business.name}
                </option>
              ))}
            </select>
          </label>
          {businessId ? <ChatThread businessId={businessId} /> : null}
        </>
      ) : null}
    </div>
  );
}
