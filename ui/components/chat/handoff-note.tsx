"use client";

import { useState } from "react";
import { Headset } from "lucide-react";

export function HandoffNote({
  ticketId,
  teamReplied = false,
}: {
  ticketId: string | null;
  teamReplied?: boolean;
}) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState<string | null>(null);

  async function copy() {
    if (!ticketId) return;
    setCopyError(null);
    try {
      await navigator.clipboard.writeText(ticketId);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
      setCopyError("Select the reference and copy it.");
    }
  }

  return (
    <div className="px-4">
      <div className="mx-auto flex w-full max-w-3xl items-start gap-3 rounded-xl border border-notice-line bg-notice px-3.5 py-3">
        <span
          className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-surface text-notice-ink"
          aria-hidden="true"
        >
          <Headset size={16} />
        </span>
        <div className="min-w-0">
          <p className="text-sm font-medium text-notice-ink">
            {teamReplied
              ? "The team replied in this chat."
              : "A team member will follow up."}
          </p>
          {ticketId ? (
            <p className="mt-1 text-sm text-notice-ink">
              Reference{" "}
              <code className="font-mono text-xs break-all">{ticketId}</code>
              <button type="button" onClick={() => void copy()} className="ml-2 font-medium text-accent">
                {copied ? "Copied" : "Copy"}
              </button>
            </p>
          ) : null}
          {copyError ? <p className="mt-1 text-sm text-danger">{copyError}</p> : null}
        </div>
      </div>
    </div>
  );
}
