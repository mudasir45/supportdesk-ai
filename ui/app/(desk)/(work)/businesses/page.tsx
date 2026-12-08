"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { ApiError, createBusiness, listBusinesses, type Business } from "@/lib/api";

export default function BusinessesPage() {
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
      await createBusiness(name);
      setName("");
      setLoading(true);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the business");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold">Businesses</h1>
        <p className="mt-1 text-sm text-muted">Create a business, then open its documents and tickets.</p>
      </div>
      <form onSubmit={onSubmit} className="flex flex-wrap items-end gap-3">
        <label className="min-w-64 flex-1 text-sm">
          Name
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            required
            className="mt-1 block w-full border border-line bg-surface px-3 py-2"
          />
        </label>
        <button
          type="submit"
          disabled={submitting || name.trim().length === 0}
          className="bg-accent px-3 py-2 text-sm text-white disabled:opacity-50"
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
                <th className="px-3 py-2 font-medium">Name</th>
                <th className="px-3 py-2 font-medium">Id</th>
                <th className="px-3 py-2 font-medium"> </th>
              </tr>
            </thead>
            <tbody>
              {businesses.map((business) => (
                <tr key={business.id} className="border-b border-line last:border-b-0">
                  <td className="px-3 py-3">{business.name}</td>
                  <td className="px-3 py-3 font-mono text-xs text-muted" title={business.id}>
                    {business.id}
                  </td>
                  <td className="px-3 py-3 text-right">
                    <Link href={`/businesses/${business.id}`} className="text-accent">
                      Open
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
