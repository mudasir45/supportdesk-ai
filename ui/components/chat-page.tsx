"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ApiError, listBusinesses, type Business } from "@/lib/api";
import { peekThread } from "@/lib/chat-session";
import { ChatThread } from "@/components/chat-thread";

export function ChatPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const requested = searchParams.get("business");
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [businessId, setBusinessId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [pendingId, setPendingId] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    listBusinesses()
      .then((rows) => {
        if (cancelled) return;
        setBusinesses(rows);
        const match = rows.find((business) => business.id === requested);
        setBusinessId(match?.id ?? rows[0]?.id ?? "");
        setError(null);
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
  }, [requested, attempt]);

  useEffect(() => {
    if (!businessId || requested === businessId) return;
    router.replace(`/chat?business=${encodeURIComponent(businessId)}`, { scroll: false });
  }, [businessId, requested, router]);

  function applyBusiness(nextId: string) {
    setPendingId(null);
    setBusinessId(nextId);
  }

  function requestSwitch(nextId: string) {
    if (nextId === businessId) return;
    const current = peekThread(businessId);
    if (current.turns.length === 0 && !current.sending) {
      applyBusiness(nextId);
      return;
    }
    setPendingId(nextId);
  }

  if (loading) {
    return <p className="px-6 py-8 text-sm text-muted">Loading businesses…</p>;
  }
  if (error) {
    return (
      <div className="px-6 py-8">
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
        <button
          type="button"
          onClick={() => {
            setLoading(true);
            setAttempt((value) => value + 1);
          }}
          className="mt-3 h-10 rounded-full bg-accent px-3.5 text-sm font-medium text-white"
        >
          Try again
        </button>
      </div>
    );
  }
  if (businesses.length === 0) {
    return (
      <p className="px-6 py-8 text-sm">
        No businesses yet.{" "}
        <Link href="/businesses" className="text-accent">
          Create one
        </Link>
        .
      </p>
    );
  }

  const selected = businesses.find((business) => business.id === businessId);
  const pending = businesses.find((business) => business.id === pendingId);

  return (
    <ChatThread
      key={businessId}
      businessId={businessId}
      businessName={selected?.name ?? ""}
      businesses={businesses}
      onBusinessChange={requestSwitch}
      switchName={pending?.name ?? null}
      onCancelSwitch={() => setPendingId(null)}
      onConfirmSwitch={() => {
        if (pendingId) applyBusiness(pendingId);
      }}
    />
  );
}
