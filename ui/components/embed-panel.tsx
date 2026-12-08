"use client";

import { useEffect, useId, useState } from "react";
import { CircleHelp, MessageCircle, X } from "lucide-react";

function uiOrigin(): string {
  return (process.env.NEXT_PUBLIC_UI_ORIGIN ?? "http://localhost:3000").replace(/\/$/, "");
}

function widgetSrc(origin: string, businessId: string): string {
  const params = new URLSearchParams({
    businessId,
    origin,
  });
  return `${origin}/embed-widget.js?${params.toString()}`;
}

function htmlSnippet(origin: string, businessId: string): string {
  return `<script src="${widgetSrc(origin, businessId)}" defer></script>`;
}

function nextSnippet(origin: string, businessId: string): string {
  return `"use client";

import Script from "next/script";

export function SupportDeskChat() {
  return (
    <Script
      src="${widgetSrc(origin, businessId)}"
      strategy="afterInteractive"
    />
  );
}

// app/layout.tsx (or any client page/layout):
// import { SupportDeskChat } from "@/components/SupportDeskChat";
// ...
// <SupportDeskChat />`;
}

function iframeSnippet(origin: string, businessId: string): string {
  const src = `${origin}/embed/${businessId}`;
  return `<iframe
  src="${src}"
  title="Support chat"
  style="width:100%;max-width:380px;height:560px;border:1px solid #d5dee8;border-radius:18px;"
></iframe>`;
}

function CopyBlock({ label, code, hint }: { label: string; code: string; hint?: string }) {
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function copy() {
    setError(null);
    try {
      await navigator.clipboard.writeText(code);
    } catch {
      const area = document.createElement("textarea");
      area.value = code;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.left = "-9999px";
      document.body.appendChild(area);
      area.select();
      const copiedWithCommand = document.execCommand("copy");
      area.remove();
      if (!copiedWithCommand) {
        setError("Could not copy. Select the snippet and copy it manually.");
        return;
      }
    }
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2000);
  }

  return (
    <section className="space-y-2">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold">{label}</h2>
          {hint ? <p className="mt-0.5 text-xs text-muted">{hint}</p> : null}
        </div>
        <button
          type="button"
          onClick={() => void copy()}
          className="h-9 shrink-0 rounded-full border border-line bg-surface px-3 text-xs"
        >
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="overflow-x-auto rounded-xl border border-line bg-paper p-3 font-mono text-xs whitespace-pre">
        {code}
      </pre>
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
    </section>
  );
}

function EmbedGuide({ open, onClose }: { open: boolean; onClose: () => void }) {
  const titleId = useId();
  if (!open) return null;
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby={titleId}
      className="fixed inset-0 z-40 flex items-end justify-end bg-ink/25 p-4 sm:items-center sm:justify-center"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md rounded-2xl border border-line bg-surface p-5 shadow-[0_24px_60px_-30px_rgba(18,24,32,0.55)]"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <p id={titleId} className="text-lg font-semibold tracking-[-0.02em]">
              Add chat to another site
            </p>
            <p className="mt-1 text-sm leading-6 text-muted">
              Use the HTML snippet on any site, or the Next.js snippet with next/script.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close guide"
            className="grid h-9 w-9 place-items-center rounded-full border border-line"
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>
        <ol className="mt-5 space-y-3 text-sm leading-6">
          <li className="flex gap-3">
            <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-paper text-xs font-semibold">
              1
            </span>
            <span>Copy the HTML or Next.js snippet for this business.</span>
          </li>
          <li className="flex gap-3">
            <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-paper text-xs font-semibold">
              2
            </span>
            <span>
              For Next.js, put the client component in your root layout and keep
              `strategy=&quot;afterInteractive&quot;`.
            </span>
          </li>
          <li className="flex gap-3">
            <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-paper text-xs font-semibold">
              3
            </span>
            <span>
              Customers get a floating Chat button. Answers still come from this business’s
              documents.
            </span>
          </li>
        </ol>
        <div className="mt-5 flex items-center gap-3 rounded-xl border border-line bg-paper px-3 py-3 text-sm">
          <span className="grid h-10 w-10 place-items-center rounded-full bg-accent text-white">
            <MessageCircle size={18} aria-hidden="true" />
          </span>
          <p className="text-muted">
            Prefer a fixed layout? Use the plain iframe snippet instead of the floating button.
          </p>
        </div>
      </div>
    </div>
  );
}

export function EmbedPanel({ businessId }: { businessId: string }) {
  const origin = uiOrigin();
  const [guideOpen, setGuideOpen] = useState(false);

  useEffect(() => {
    if (!guideOpen) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setGuideOpen(false);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [guideOpen]);

  return (
    <div className="relative max-w-3xl space-y-6">
      <p className="text-sm leading-6 text-muted">
        Add the floating Chat button to another website. Use the Next.js snippet for App Router
        apps.
      </p>
      <CopyBlock
        label="HTML / any website"
        hint="Paste before </body>. Works on WordPress, Shopify, and plain HTML."
        code={htmlSnippet(origin, businessId)}
      />
      <CopyBlock
        label="Next.js App Router"
        hint="Create a client component and render it once in app/layout.tsx."
        code={nextSnippet(origin, businessId)}
      />
      <CopyBlock
        label="Plain iframe"
        hint="Use this when you want chat embedded in a page, not a floating button."
        code={iframeSnippet(origin, businessId)}
      />
      <button
        type="button"
        onClick={() => setGuideOpen(true)}
        aria-label="Open embed guide"
        className="fixed right-5 bottom-5 z-30 inline-flex h-12 items-center gap-2 rounded-full bg-accent px-4 text-sm font-medium text-white shadow-[0_16px_36px_-18px_rgba(18,24,32,0.55)] md:right-8 md:bottom-8"
      >
        <CircleHelp size={18} aria-hidden="true" />
        Embed guide
      </button>
      <EmbedGuide open={guideOpen} onClose={() => setGuideOpen(false)} />
    </div>
  );
}
