"use client";

import { useEffect, useRef } from "react";
import { ChevronDown, SquarePen } from "lucide-react";
import type { Business } from "@/lib/api";

export function ThreadHeader({
  businessName,
  businesses,
  businessId,
  documentLine,
  onBusinessChange,
  canStartNew,
  confirmNew,
  sending,
  onAskNew,
  onCancelNew,
  onConfirmNew,
  switchName,
  onCancelSwitch,
  onConfirmSwitch,
}: {
  businessName: string;
  businesses?: Business[];
  businessId: string;
  documentLine: string;
  onBusinessChange?: (businessId: string) => void;
  canStartNew: boolean;
  confirmNew: boolean;
  sending: boolean;
  onAskNew: () => void;
  onCancelNew: () => void;
  onConfirmNew: () => void;
  switchName: string | null;
  onCancelSwitch?: () => void;
  onConfirmSwitch?: () => void;
}) {
  const stayRef = useRef<HTMLButtonElement>(null);
  const keepRef = useRef<HTMLButtonElement>(null);
  const canSwitch = Boolean(businesses && businesses.length > 1 && onBusinessChange);

  useEffect(() => {
    if (switchName) stayRef.current?.focus();
    else if (confirmNew) keepRef.current?.focus();
  }, [switchName, confirmNew]);

  useEffect(() => {
    if (!switchName && !confirmNew) return;
    function onKey(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      onCancelNew();
      onCancelSwitch?.();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [switchName, confirmNew, onCancelNew, onCancelSwitch]);

  return (
    <div className="shrink-0 border-b border-line bg-surface">
      <header className="flex items-center gap-3 px-4 py-3.5 md:px-5">
        <div className="min-w-0 flex-1">
          {canSwitch ? <h1 className="sr-only">Chat with {businessName}</h1> : null}
          {canSwitch ? (
            <label className="relative inline-flex max-w-full items-center">
              <span className="sr-only">Business</span>
              <select
                value={businessId}
                onChange={(event) => onBusinessChange?.(event.target.value)}
                className="max-w-full cursor-pointer appearance-none border-0 bg-transparent pr-6 text-[17px] font-semibold tracking-[-0.02em] text-ink"
              >
                {businesses?.map((business) => (
                  <option key={business.id} value={business.id}>
                    {business.name}
                  </option>
                ))}
              </select>
              <ChevronDown
                size={16}
                aria-hidden="true"
                className="pointer-events-none absolute right-0 text-muted"
              />
            </label>
          ) : (
            <h1 className="truncate text-[17px] font-semibold tracking-[-0.02em]">
              {businessName || "Chat"}
            </h1>
          )}
          <p className="truncate text-sm text-muted">{documentLine}</p>
        </div>
        <button
          type="button"
          onClick={onAskNew}
          disabled={!canStartNew}
          aria-expanded={confirmNew}
          className="inline-flex h-10 shrink-0 items-center gap-1.5 rounded-full border border-line bg-surface px-3 text-sm disabled:opacity-40"
        >
          <SquarePen size={15} aria-hidden="true" />
          New chat
        </button>
      </header>
      {switchName ? (
        <div role="region" aria-label="Confirm business switch" className="border-t border-line px-4 py-3">
          <p className="text-sm leading-6">
            Switch to {switchName}? This chat stays saved for {businessName}, and {switchName}{" "}
            starts its own conversation.
          </p>
          {sending ? (
            <p className="mt-1 text-sm text-muted">
              A reply still on the way will be kept on {businessName}.
            </p>
          ) : null}
          <div className="mt-3 flex gap-2">
            <button
              ref={stayRef}
              type="button"
              onClick={onCancelSwitch}
              className="h-10 rounded-full border border-line bg-surface px-3.5 text-sm"
            >
              Stay
            </button>
            <button
              type="button"
              onClick={onConfirmSwitch}
              className="h-10 rounded-full bg-accent px-3.5 text-sm font-medium text-white"
            >
              Switch
            </button>
          </div>
        </div>
      ) : null}
      {confirmNew ? (
        <div role="region" aria-label="Confirm new chat" className="border-t border-line px-4 py-3">
          <p className="text-sm leading-6">
            Start a new chat with {businessName}? This one is removed from the session.
          </p>
          {sending ? (
            <p className="mt-1 text-sm text-muted">The reply in progress will not be added.</p>
          ) : null}
          <div className="mt-3 flex gap-2">
            <button
              ref={keepRef}
              type="button"
              onClick={onCancelNew}
              className="h-10 rounded-full border border-line bg-surface px-3.5 text-sm"
            >
              Keep this chat
            </button>
            <button
              type="button"
              onClick={onConfirmNew}
              className="h-10 rounded-full bg-accent px-3.5 text-sm font-medium text-white"
            >
              Start new chat
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
