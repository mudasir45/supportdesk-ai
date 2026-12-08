"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, KeyboardEvent, useCallback, useEffect, useState } from "react";
import { ChevronRight } from "lucide-react";
import { ApiError, createBusiness, listBusinesses, type Business } from "@/lib/api";

export default function BusinessesPage() {
  const router = useRouter();
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [name, setName] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const rows = await listBusinesses();
      setBusinesses(rows);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load businesses");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    listBusinesses()
      .then((rows) => {
        if (cancelled) return;
        setBusinesses(rows);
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
  }, []);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const created = await createBusiness(name);
      setName("");
      router.push(`/businesses/${created.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the business");
      setSubmitting(false);
    }
  }

  function openBusiness(businessId: string) {
    router.push(`/businesses/${businessId}`);
  }

  function onRowKey(event: KeyboardEvent<HTMLTableRowElement>, businessId: string) {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    openBusiness(businessId);
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-display text-3xl font-medium tracking-[-0.02em]">Businesses</h1>
        <p className="mt-2 text-sm leading-6 text-muted">
          Create a business, then open it for documents, tickets, and the embed widget.
        </p>
      </div>
      <form onSubmit={onSubmit} className="flex flex-wrap items-end gap-3">
        <label className="min-w-64 flex-1 text-sm">
          Name
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            required
            className="mt-1 block w-full rounded-xl border border-line bg-surface px-3 py-2"
          />
        </label>
        <button
          type="submit"
          disabled={submitting || name.trim().length === 0}
          className="h-10 rounded-full bg-accent px-3.5 text-sm font-medium text-white disabled:opacity-50"
        >
          {submitting ? "Creating…" : "Create business"}
        </button>
      </form>
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
      {loading ? <p className="text-sm text-muted">Loading businesses…</p> : null}
      {!loading && !error && businesses.length === 0 ? (
        <p className="text-sm text-muted">No businesses yet.</p>
      ) : null}
      {businesses.length > 0 ? (
        <div className="overflow-x-auto border border-line bg-surface">
          <table className="w-full min-w-[28rem] text-left text-sm">
            <thead className="border-b border-line text-muted">
              <tr>
                <th className="px-4 py-3 font-medium">Name</th>
                <th className="px-4 py-3 font-medium">Id</th>
                <th className="px-4 py-3 font-medium">
                  <span className="sr-only">Open</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {businesses.map((business) => (
                <tr
                  key={business.id}
                  tabIndex={0}
                  role="link"
                  aria-label={`Open ${business.name}`}
                  onClick={() => openBusiness(business.id)}
                  onKeyDown={(event) => onRowKey(event, business.id)}
                  className="cursor-pointer border-b border-line last:border-b-0 hover:bg-paper focus-visible:bg-paper"
                >
                  <td className="px-4 py-3 font-medium">{business.name}</td>
                  <td className="px-4 py-3 font-mono text-xs text-muted" title={business.id}>
                    {business.id}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      href={`/businesses/${business.id}`}
                      className="inline-flex items-center gap-1 text-accent"
                      onClick={(event) => event.stopPropagation()}
                    >
                      Open
                      <ChevronRight size={14} aria-hidden="true" />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
