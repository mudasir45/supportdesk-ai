"use client";

import { useState } from "react";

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
  button.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:2147483000;border:0;background:#0F6F6A;color:#fff;padding:12px 16px;font:600 14px/1 sans-serif;cursor:pointer;";
  var panel = document.createElement("div");
  panel.style.cssText = "display:none;position:fixed;right:16px;bottom:68px;z-index:2147483000;width:min(380px,calc(100vw - 24px));height:min(560px,calc(100vh - 96px));background:#fff;border:1px solid #E2E8EE;";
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
  return `<iframe src="${src}" title="Support chat" style="width:100%;max-width:380px;height:560px;border:1px solid #E2E8EE;"></iframe>`;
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
        <button type="button" onClick={copy} className="border border-line bg-surface px-2 py-1 text-xs">
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="overflow-x-auto border border-line bg-paper p-3 font-mono text-xs whitespace-pre">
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

export function EmbedPanel({ businessId }: { businessId: string }) {
  const origin = uiOrigin();
  return (
    <div className="max-w-3xl space-y-6">
      <p className="text-sm text-muted">
        Paste the script on the business site. It adds a chat button that opens this desk.
      </p>
      <CopyBlock label="Floating button" code={widgetSnippet(origin, businessId)} />
      <CopyBlock label="Plain iframe" code={iframeSnippet(origin, businessId)} />
    </div>
  );
}
