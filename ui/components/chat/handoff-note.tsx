"use client";

import { FormEvent, useState } from "react";
import { X } from "lucide-react";
import { ApiError, attachConversationEmail } from "@/lib/api";

export function HandoffNote({
  businessId,
  conversationId,
  note: _note,
  offerEmail,
  contactSaved,
  onSaved,
  onDismiss,
}: {
  businessId: string;
  conversationId?: string;
  note?: string | null;
  offerEmail: boolean;
  contactSaved: boolean;
  onSaved: () => void;
  onDismiss: () => void;
}) {
  const [email, setEmail] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const label = "A person on the team can see this.";

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!conversationId || !email.trim()) return;
    setSaving(true);
    setError(null);
    try {
      await attachConversationEmail(businessId, conversationId, email.trim());
      onSaved();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save that email.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="relative mt-3 max-w-[36rem] rounded-xl border border-line bg-paper px-3.5 py-3">
      <button
        type="button"
        onClick={onDismiss}
        aria-label="Dismiss"
        className="absolute top-2 right-2 grid h-8 w-8 place-items-center rounded-full text-muted hover:bg-surface hover:text-ink"
      >
        <X size={16} aria-hidden="true" />
      </button>
      <p className="pr-8 text-sm leading-6 text-ink">{label}</p>
      {contactSaved ? (
        <p className="mt-1 text-sm text-muted">Saved.</p>
      ) : offerEmail && conversationId ? (
        <form onSubmit={(event) => void save(event)} className="mt-2 flex flex-col gap-2">
          <label className="sr-only" htmlFor={`followup-email-${conversationId}`}>
            Email, optional
          </label>
          <input
            id={`followup-email-${conversationId}`}
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="Email (optional)"
            className="h-10 w-full rounded-full border border-line bg-surface px-3.5 text-sm"
          />
          <button
            type="submit"
            disabled={saving || !email.trim()}
            className="h-10 w-full rounded-full bg-accent px-3.5 text-sm font-medium text-white disabled:opacity-40"
          >
            {saving ? "Saving…" : "Save email"}
          </button>
        </form>
      ) : null}
      {error ? (
        <p role="alert" className="mt-1 text-sm text-danger">
          {error}
        </p>
      ) : null}
    </div>
  );
}
