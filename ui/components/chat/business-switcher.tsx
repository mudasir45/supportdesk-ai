"use client";

import { useEffect, useId, useRef, useState } from "react";
import { Check, ChevronDown } from "lucide-react";
import type { Business } from "@/lib/api";

export function BusinessSwitcher({
  businesses,
  businessId,
  businessName,
  onBusinessChange,
}: {
  businesses: Business[];
  businessId: string;
  businessName: string;
  onBusinessChange: (businessId: string) => void;
}) {
  const listId = useId();
  const root = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open) return;
    function onPointer(event: MouseEvent) {
      if (!root.current?.contains(event.target as Node)) setOpen(false);
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }
    window.addEventListener("mousedown", onPointer);
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("mousedown", onPointer);
      window.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <div ref={root} className="relative max-w-full">
      <h1 className="sr-only">Chat with {businessName}</h1>
      <button
        type="button"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        onClick={() => setOpen((value) => !value)}
        className="inline-flex max-w-full items-center gap-1.5 rounded-lg px-1.5 py-1 text-left text-[17px] font-semibold tracking-[-0.02em] text-ink hover:bg-paper"
      >
        <span className="truncate">{businessName}</span>
        <ChevronDown size={16} aria-hidden="true" className="shrink-0 text-muted" />
      </button>
      {open ? (
        <ul
          id={listId}
          role="listbox"
          aria-label="Business"
          className="absolute top-[calc(100%+0.35rem)] left-0 z-20 min-w-[14rem] max-w-[min(20rem,calc(100vw-2rem))] overflow-hidden rounded-xl border border-line bg-surface py-1 shadow-[0_18px_40px_-24px_rgba(18,24,32,0.55)]"
        >
          {businesses.map((business) => {
            const selected = business.id === businessId;
            return (
              <li key={business.id} role="option" aria-selected={selected}>
                <button
                  type="button"
                  onClick={() => {
                    setOpen(false);
                    if (!selected) onBusinessChange(business.id);
                  }}
                  className={`flex w-full items-center gap-2 px-3 py-2.5 text-left text-sm ${
                    selected ? "bg-paper font-medium text-ink" : "text-ink hover:bg-paper"
                  }`}
                >
                  <span className="min-w-0 flex-1 truncate">{business.name}</span>
                  {selected ? <Check size={15} aria-hidden="true" className="shrink-0 text-accent" /> : null}
                </button>
              </li>
            );
          })}
        </ul>
      ) : null}
    </div>
  );
}
