(function () {
  "use strict";

  var current = document.currentScript;
  if (!current) {
    var scripts = document.getElementsByTagName("script");
    for (var i = scripts.length - 1; i >= 0; i -= 1) {
      var candidate = scripts[i];
      if (
        candidate.src &&
        candidate.src.indexOf("embed-widget.js") !== -1
      ) {
        current = candidate;
        break;
      }
    }
  }
  var scriptUrl = current && current.src ? new URL(current.src, window.location.href) : null;
  var origin =
    (current && current.getAttribute("data-origin")) ||
    (scriptUrl && scriptUrl.searchParams.get("origin")) ||
    (scriptUrl ? scriptUrl.origin : window.location.origin);
  var businessId =
    (current && current.getAttribute("data-business-id")) ||
    (scriptUrl && scriptUrl.searchParams.get("businessId")) ||
    (window.SupportDeskEmbed && window.SupportDeskEmbed.businessId) ||
    "";

  if (!businessId) {
    console.error("[SupportDesk] Missing data-business-id on the embed script.");
    return;
  }

  if (document.getElementById("supportdesk-embed-root")) return;

  origin = String(origin).replace(/\/$/, "");
  var root = document.createElement("div");
  root.id = "supportdesk-embed-root";
  root.setAttribute("data-supportdesk", "true");

  var panel = document.createElement("div");
  panel.id = "supportdesk-embed-panel";
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-label", "Support chat");
  panel.hidden = true;
  panel.style.cssText = [
    "position:fixed",
    "right:16px",
    "bottom:88px",
    "z-index:2147483000",
    "width:min(380px,calc(100vw - 24px))",
    "height:min(560px,calc(100vh - 112px))",
    "background:#fbfcfe",
    "border:1px solid #d5dee8",
    "border-radius:20px",
    "overflow:hidden",
    "box-shadow:0 24px 48px -24px rgba(18,24,32,.55)",
  ].join(";");

  var frame = document.createElement("iframe");
  frame.src = origin + "/embed/" + encodeURIComponent(businessId);
  frame.title = "Support chat";
  frame.allow = "clipboard-write";
  frame.style.cssText = "display:block;width:100%;height:100%;border:0;background:#fbfcfe;";
  panel.appendChild(frame);

  var button = document.createElement("button");
  button.type = "button";
  button.id = "supportdesk-embed-button";
  button.setAttribute("aria-label", "Open chat");
  button.setAttribute("aria-expanded", "false");
  button.setAttribute("aria-controls", "supportdesk-embed-panel");
  button.style.cssText = [
    "position:fixed",
    "right:16px",
    "bottom:16px",
    "z-index:2147483001",
    "display:inline-flex",
    "align-items:center",
    "gap:10px",
    "height:56px",
    "padding:0 18px 0 14px",
    "border:0",
    "border-radius:999px",
    "background:linear-gradient(180deg,#24558f 0%,#1a3f73 100%)",
    "color:#fff",
    "font:600 15px/1 system-ui,-apple-system,Segoe UI,sans-serif",
    "letter-spacing:-0.01em",
    "cursor:pointer",
    "box-shadow:0 16px 32px -16px rgba(26,63,115,.85),0 0 0 1px rgba(255,255,255,.12) inset",
    "transition:transform .15s ease,box-shadow .15s ease",
  ].join(";");

  var icon = document.createElement("span");
  icon.setAttribute("aria-hidden", "true");
  icon.style.cssText =
    "display:grid;place-items:center;width:28px;height:28px;border-radius:999px;background:rgba(255,255,255,.16);";
  icon.innerHTML =
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M5 6.75A2.75 2.75 0 0 1 7.75 4h8.5A2.75 2.75 0 0 1 19 6.75v6.5A2.75 2.75 0 0 1 16.25 16H12l-3.8 3.2c-.7.58-1.7.08-1.7-.82V16H7.75A2.75 2.75 0 0 1 5 13.25v-6.5Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M9 9.25h6M9 12.25h4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>';

  var label = document.createElement("span");
  label.textContent = "Chat";

  button.appendChild(icon);
  button.appendChild(label);

  function setOpen(open) {
    panel.hidden = !open;
    button.setAttribute("aria-expanded", open ? "true" : "false");
    button.setAttribute("aria-label", open ? "Close chat" : "Open chat");
    label.textContent = open ? "Close" : "Chat";
  }

  button.addEventListener("mouseenter", function () {
    button.style.transform = "translateY(-1px)";
  });
  button.addEventListener("mouseleave", function () {
    button.style.transform = "none";
  });
  button.addEventListener("click", function () {
    setOpen(panel.hidden);
  });

  function mount() {
    if (!document.body) return;
    root.appendChild(panel);
    root.appendChild(button);
    document.body.appendChild(root);
  }

  if (document.body) mount();
  else document.addEventListener("DOMContentLoaded", mount);
})();
