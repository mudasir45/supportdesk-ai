"use client";

import { FormEvent, useEffect, useState } from "react";
import { ApiError, deleteBusiness, getBusiness, updateBusiness, type BusinessVoice } from "@/lib/api";

const options: { value: BusinessVoice; label: string; detail: string }[] = [
  {
    value: "assistant",
    label: "Assistant",
    detail: "Talks about the business in the third person.",
  },
  {
    value: "first_person",
    label: "First person",
    detail: "Speaks as the owner.",
  },
];

export function BusinessSettings({
  businessId,
  onRenamed,
  onDeleted,
}: {
  businessId: string;
  onRenamed: (name: string) => void;
  onDeleted: () => void;
}) {
  const [name, setName] = useState("");
  const [savedName, setSavedName] = useState("");
  const [voice, setVoice] = useState<BusinessVoice>("assistant");
  const [saved, setSaved] = useState<BusinessVoice>("assistant");
  const [status, setStatus] = useState<"loading" | "ready" | "saving">("loading");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getBusiness(businessId)
      .then((business) => {
        if (cancelled) return;
        setName(business.name);
        setSavedName(business.name);
        setVoice(business.voice);
        setSaved(business.voice);
        setStatus("ready");
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof ApiError ? err.message : "Could not load settings");
        setStatus("ready");
      });
    return () => {
      cancelled = true;
    };
  }, [businessId]);

  async function save(next: BusinessVoice) {
    setVoice(next);
    setNotice(null);
    setError(null);
    setStatus("saving");
    try {
      const updated = await updateBusiness(businessId, { voice: next });
      setVoice(updated.voice);
      setSaved(updated.voice);
      setNotice("Saved.");
    } catch (err) {
      setVoice(saved);
      setError(err instanceof ApiError ? err.message : "Could not save that voice");
    } finally {
      setStatus("ready");
    }
  }

  async function rename(event: FormEvent) {
    event.preventDefault();
    const next = name.trim();
    if (!next || next === savedName) return;
    setNotice(null);
    setError(null);
    setStatus("saving");
    try {
      const updated = await updateBusiness(businessId, { name: next });
      setName(updated.name);
      setSavedName(updated.name);
      onRenamed(updated.name);
      setNotice("Name saved.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not rename this business");
    } finally {
      setStatus("ready");
    }
  }

  async function remove() {
    setDeleting(true);
    setError(null);
    try {
      await deleteBusiness(businessId);
      const key = `supportdesk.conversation.${businessId}`;
      localStorage.removeItem(key);
      sessionStorage.removeItem(key);
      onDeleted();
    } catch (err) {
      setDeleting(false);
      setError(err instanceof ApiError ? err.message : "Could not delete this business");
    }
  }

  return (
    <div className="max-w-xl space-y-10">
    <section className="space-y-4">
      <div>
        <h2 className="font-display text-xl font-medium">Name</h2>
        <p className="mt-1 text-sm text-muted">Shown in the desk, the chat header, and the widget.</p>
      </div>
      <form onSubmit={(event) => void rename(event)} className="flex flex-wrap items-end gap-3">
        <label className="min-w-64 flex-1 text-sm">
          Business name
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            required
            maxLength={120}
            disabled={status !== "ready"}
            className="mt-1 block w-full rounded-xl border border-line bg-surface px-3 py-2"
          />
        </label>
        <button
          type="submit"
          disabled={status !== "ready" || name.trim().length === 0 || name.trim() === savedName}
          className="h-10 rounded-full bg-accent px-3.5 text-sm font-medium text-white disabled:opacity-50"
        >
          {status === "saving" ? "Saving…" : "Save name"}
        </button>
      </form>
    </section>
    <section className="space-y-4">
      <div>
        <h2 className="font-display text-xl font-medium">Voice</h2>
        <p className="mt-1 text-sm text-muted">
          How the assistant talks about this business in chat and in notes a customer can see.
        </p>
      </div>
      {status === "loading" ? <p className="text-sm text-muted">Loading settings…</p> : null}
      <div className="space-y-2" role="radiogroup" aria-label="Voice">
        {options.map((option) => (
          <label
            key={option.value}
            className="flex cursor-pointer items-start gap-3 rounded-xl border border-line bg-paper px-3.5 py-3"
          >
            <input
              type="radio"
              name="voice"
              value={option.value}
              checked={voice === option.value}
              disabled={status !== "ready"}
              onChange={() => void save(option.value)}
              className="mt-1"
            />
            <span>
              <span className="block text-sm font-medium">{option.label}</span>
              <span className="block text-sm text-muted">{option.detail}</span>
            </span>
          </label>
        ))}
      </div>
      {notice ? <p className="text-sm text-muted">{notice}</p> : null}
    </section>
    <section className="space-y-3 border-t border-line pt-8">
      <div>
        <h2 className="font-display text-xl font-medium">Delete business</h2>
        <p className="mt-1 text-sm text-muted">
          Removes this business and its documents, chats, and tickets.
        </p>
      </div>
      {confirmDelete ? (
        <div className="space-y-3 rounded-xl border border-line bg-paper px-3.5 py-3">
          <p className="text-sm">This cannot be undone.</p>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => void remove()}
              disabled={deleting}
              className="h-10 rounded-full bg-danger px-3.5 text-sm font-medium text-white disabled:opacity-50"
            >
              {deleting ? "Deleting…" : "Delete business"}
            </button>
            <button
              type="button"
              onClick={() => setConfirmDelete(false)}
              disabled={deleting}
              className="h-10 rounded-full border border-line px-3.5 text-sm"
            >
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setConfirmDelete(true)}
          className="h-10 rounded-full border border-line px-3.5 text-sm text-danger"
        >
          Delete business
        </button>
      )}
    </section>
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
    </div>
  );
}
