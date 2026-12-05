"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { ApiError, createBusiness, listBusinesses, type Business } from "@/lib/api";

export default function BusinessesPage() {
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [name, setName] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setBusinesses(await listBusinesses());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load businesses");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await createBusiness(name);
      setName("");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create business");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main style={{ fontFamily: "sans-serif", maxWidth: 640, margin: "2rem auto", padding: "0 1rem" }}>
      <h1>Businesses</h1>
      <form onSubmit={onSubmit} style={{ display: "flex", gap: "0.5rem", marginBottom: "1.5rem" }}>
        <label style={{ flex: 1 }}>
          Name
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            required
            style={{ display: "block", width: "100%", marginTop: "0.25rem", padding: "0.5rem" }}
          />
        </label>
        <button type="submit" disabled={submitting} style={{ alignSelf: "end", padding: "0.5rem 1rem" }}>
          {submitting ? "Creating…" : "Create"}
        </button>
      </form>
      {loading ? <p>Loading businesses…</p> : null}
      {error ? <p role="alert">{error}</p> : null}
      {!loading && !error && businesses.length === 0 ? <p>No businesses yet.</p> : null}
      <ul>
        {businesses.map((business) => (
          <li key={business.id}>
            {business.name} <code>{business.id}</code>
          </li>
        ))}
      </ul>
    </main>
  );
}
