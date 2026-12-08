"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { FeedbackRating } from "@/lib/api";
import { hasFollowupNote } from "@/lib/chat-presentation";
import type { ChatTurn } from "@/lib/chat-session";
import { AssistantTurn } from "@/components/chat/assistant-turn";
import { EmptyThread } from "@/components/chat/empty-thread";
import { UserTurn } from "@/components/chat/user-turn";

export function MessageList({
  turns,
  sending,
  hydrated,
  pin,
  businessName,
  blurb,
  prompts,
  onPrompt,
  onRate,
  businessId,
  conversationId,
  onContactSaved,
  onDismissNote,
}: {
  turns: ChatTurn[];
  sending: boolean;
  hydrated: boolean;
  pin: number;
  businessName: string;
  blurb: string;
  prompts: string[];
  onPrompt: (prompt: string) => void;
  onRate: (messageId: string, rating: FeedbackRating) => Promise<void>;
  businessId: string;
  conversationId?: string;
  onContactSaved: (turnId: string) => void;
  onDismissNote: (turnId: string) => void;
}) {
  const scroller = useRef<HTMLDivElement>(null);
  const stick = useRef(true);
  const seenPin = useRef(pin);
  const [away, setAway] = useState(false);
  const [openSources, setOpenSources] = useState<Record<string, boolean>>({});
  const [hit, setHit] = useState<string | null>(null);
  const latest = turns[turns.length - 1];
  const live = !hydrated
    ? ""
    : latest?.streaming
      ? latest.pending || ""
      : pin > 0 && latest?.role === "assistant"
        ? latest.content.trim() || "No answer text was returned."
        : "";

  useLayoutEffect(() => {
    const element = scroller.current;
    if (!element) return;
    if (seenPin.current !== pin) {
      seenPin.current = pin;
      stick.current = true;
      setAway(false);
    }
    if (!stick.current) return;
    element.scrollTop = element.scrollHeight;
  }, [pin, turns, sending, hydrated]);

  useEffect(() => {
    if (!hit) return;
    const element = document.getElementById(hit);
    if (!element) return;
    element.scrollIntoView({ block: "nearest" });
    element.focus({ preventScroll: true });
  }, [hit, openSources]);

  function onScroll() {
    const element = scroller.current;
    if (!element) return;
    const distance = element.scrollHeight - element.scrollTop - element.clientHeight;
    const near = distance < 80;
    stick.current = near;
    setAway(!near);
  }

  function jump() {
    const element = scroller.current;
    if (!element) return;
    stick.current = true;
    setAway(false);
    element.scrollTop = element.scrollHeight;
  }

  function cite(turnId: string, index: number) {
    setOpenSources((current) => ({ ...current, [turnId]: true }));
    setHit(`source-${turnId}-${index}`);
  }

  const showEmpty = hydrated && turns.length === 0 && !sending;
  const latestFollowupId = [...turns].reverse().find((turn) => hasFollowupNote(turn))?.id;

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="sr-only" aria-live="polite" aria-atomic="true">
        {live}
      </div>
      <div
        ref={scroller}
        onScroll={onScroll}
        aria-label="Conversation"
        aria-busy={sending}
        className="chat-scroll min-h-0 flex-1 overflow-y-auto"
      >
        <div
          className={`mx-auto flex w-full max-w-3xl flex-col gap-7 px-4 py-8 ${
            showEmpty ? "min-h-full justify-center" : ""
          }`}
        >
          {!hydrated ? <p className="text-sm text-muted">Loading conversation…</p> : null}
          {showEmpty ? (
            <EmptyThread
              businessName={businessName}
              blurb={blurb}
              prompts={prompts}
              onPrompt={onPrompt}
            />
          ) : null}
          {turns.map((turn, index) =>
            turn.role === "user" ? (
              <UserTurn
                key={turn.id}
                turn={turn}
                arrive={pin > 0 && index >= turns.length - 2}
              />
            ) : (
              <AssistantTurn
                key={turn.id}
                turn={turn}
                businessName={businessName}
                arrive={pin > 0 && index >= turns.length - 2}
                sourcesOpen={Boolean(openSources[turn.id])}
                activeSource={
                  hit?.startsWith(`source-${turn.id}-`)
                    ? Number(hit.slice(`source-${turn.id}-`.length))
                    : null
                }
                onToggleSources={() =>
                  setOpenSources((current) => ({ ...current, [turn.id]: !current[turn.id] }))
                }
                onCite={(sourceIndex) => cite(turn.id, sourceIndex)}
                onRate={onRate}
                businessId={businessId}
                conversationId={conversationId}
                offerEmail={turn.id === latestFollowupId && turn.offerEmail !== false}
                onContactSaved={() => onContactSaved(turn.id)}
                onDismissNote={() => onDismissNote(turn.id)}
              />
            ),
          )}
        </div>
      </div>
      {away ? (
        <div className="flex shrink-0 justify-center px-4 py-1.5">
          <button
            type="button"
            onClick={jump}
            className="h-8 rounded-full border border-line bg-surface px-3 text-xs text-ink"
          >
            Jump to latest
          </button>
        </div>
      ) : null}
    </div>
  );
}
