"use client";

import { FormEvent, KeyboardEvent, useEffect, useId, useRef, useState } from "react";
import { ArrowUp } from "lucide-react";

export function Composer({
  sending,
  onSend,
}: {
  sending: boolean;
  onSend: (question: string) => void;
}) {
  const hintId = useId();
  const fieldId = useId();
  const field = useRef<HTMLTextAreaElement>(null);
  const wasSending = useRef(false);
  const [draft, setDraft] = useState("");

  useEffect(() => {
    const element = field.current;
    if (!element) return;
    element.style.height = "0px";
    element.style.height = `${Math.min(element.scrollHeight, 160)}px`;
  }, [draft]);

  useEffect(() => {
    if (wasSending.current && !sending) {
      const coarse = window.matchMedia("(pointer: coarse)").matches;
      if (!coarse && document.activeElement === document.body) {
        field.current?.focus();
      }
    }
    wasSending.current = sending;
  }, [sending]);

  function submit(event?: FormEvent<HTMLFormElement>) {
    event?.preventDefault();
    const question = draft.trim();
    if (!question || sending) return;
    setDraft("");
    onSend(question);
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    const coarse = window.matchMedia("(pointer: coarse)").matches;
    if (coarse) return;
    event.preventDefault();
    submit();
  }

  const canSend = draft.trim().length > 0 && !sending;

  return (
    <form
      onSubmit={submit}
      aria-busy={sending}
      className="shrink-0 px-4 pt-2 pb-[max(1rem,env(safe-area-inset-bottom))]"
    >
      <div className="composer mx-auto w-full max-w-3xl rounded-2xl border border-line bg-surface shadow-[0_10px_28px_-18px_rgba(18,24,32,0.55)]">
        <div className="flex items-end gap-2 py-1.5 pr-1.5 pl-4">
          <label className="sr-only" htmlFor={fieldId}>
            Message
          </label>
          <textarea
            ref={field}
            id={fieldId}
            rows={1}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={onKeyDown}
            placeholder="Ask a question about this business"
            aria-describedby={hintId}
            className="max-h-40 min-h-11 flex-1 resize-none border-0 bg-transparent py-2.5 text-base leading-6 text-ink placeholder:text-muted"
          />
          <button
            type="submit"
            disabled={!canSend}
            aria-label={sending ? "Sending" : "Send"}
            className="mb-1 grid h-11 w-11 shrink-0 place-items-center rounded-full bg-accent text-white disabled:opacity-40"
          >
            <ArrowUp size={18} aria-hidden="true" />
          </button>
        </div>
      </div>
      <p
        id={hintId}
        className="mx-auto mt-2 hidden w-full max-w-3xl text-xs text-muted [@media(pointer:fine)]:block"
      >
        Enter to send. Shift+Enter for a new line.
      </p>
    </form>
  );
}
