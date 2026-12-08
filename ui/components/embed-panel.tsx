"use client";

import { useEffect, useId, useState } from "react";
import { CircleHelp, MessageCircle, X } from "lucide-react";

function uiOrigin(): string {
  return (process.env.NEXT_PUBLIC_UI_ORIGIN ?? "http://localhost:3000").replace(/\/$/, "");
}

function widgetSnippet(origin: string, businessId: string): string {
  return `<script>
(function () {
  var origin = ${JSON.stringify(origin)};
  var businessId = ${JSON.stringify(businessId)};
  var button = document.createElement("button");
  button.type = "button";
  button.textContent = "Chat";
  button.setAttribute("aria-label", "Open chat");
  button.setAttribute("aria-expanded", "false");
  button.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:2147483000;border:0;border-radius:999px;background:#1a3f73;color:#fff;padding:12px 16px;font:600 14px/1 Outfit,system-ui,sans-serif;box-shadow:0 12px 28px -14px rgba(18,24,32,.55);cursor:pointer;";
  var panel = document.createElement("div");
  panel.style.cssText = "display:none;position:fixed;right:16px;bottom:68px;z-index:2147483000;width:min(380px,calc(100vw - 24px));height:min(560px,calc(100vh - 96px));background:#fbfcfe;border:1px solid #d5dee8;border-radius:18px;overflow:hidden;box-shadow:0 22px 48px -28px rgba(18,24,32,.55);";
  var frame = document.createElement("iframe");
  frame.src = origin + "/embed/" + businessId;
  frame.title = "Support chat";
  frame.style.cssText = "width:100%;height:100%;border:0;";
  panel.appendChild(frame);
  button.addEventListener("click", function () {
    var open = panel.style.display === "none";
    panel.style.display = open ? "block" : "none";
    button.setAttribute("aria-expanded", open ? "true" : "false");
  });
  document.body.appendChild(panel);
  document.body.appendChild(button);
})();
</script>`;
}

function iframeSnippet(origin: string, businessId: string): string {
  const src = `${origin}/embed/${businessId}`;
  return `<iframe src="${src}" title="Support chat" style="width:100%;max-width:380px;height:560px;border:1px solid #d5dee8;border-radius:18px;"></iframe>`;
}

function CopyBlock({ label, code }: { label: string; code: string }) {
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
        <h2 className="text-sm font-semibold">{label}</h2>
        <button
          type="button"
          onClick={() => void copy()}
          className="h-9 rounded-full border border-line bg-surface px-3 text-xs"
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
              The floating button opens this business chat on your public website.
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
            <span>Copy the floating button snippet from this page.</span>
          </li>
          <li className="flex gap-3">
            <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-paper text-xs font-semibold">
              2
            </span>
            <span>Paste it before the closing body tag on the business website.</span>
          </li>
          <li className="flex gap-3">
            <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-paper text-xs font-semibold">
              3
            </span>
            <span>
              Customers see a Chat button in the corner. Answers still come from this business’s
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
        Paste the script on the business site. It adds a floating Chat button that opens this desk.
      </p>
      <CopyBlock label="Floating button" code={widgetSnippet(origin, businessId)} />
      <CopyBlock label="Plain iframe" code={iframeSnippet(origin, businessId)} />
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
