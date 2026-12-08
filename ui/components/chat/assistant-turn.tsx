"use client";

import { useState } from "react";
import { ThumbsDown, ThumbsUp } from "lucide-react";
import { ApiError, type FeedbackRating } from "@/lib/api";
import {
  businessInitial,
  hasFollowupNote,
  messageClock,
  modeLabel,
  sourceDetail,
} from "@/lib/chat-presentation";
import type { ChatTurn } from "@/lib/chat-session";
import { AnswerBody } from "@/components/chat/answer-body";
import { HandoffNote } from "@/components/chat/handoff-note";

export function AssistantTurn({
  turn,
  businessName,
  arrive,
  sourcesOpen,
  activeSource,
  onToggleSources,
  onCite,
  onRate,
  businessId,
  conversationId,
  offerEmail,
  onContactSaved,
  onDismissNote,
}: {
  turn: ChatTurn;
  businessName: string;
  arrive: boolean;
  sourcesOpen: boolean;
  activeSource: number | null;
  onToggleSources: () => void;
  onCite: (index: number) => void;
  onRate: (messageId: string, rating: FeedbackRating) => Promise<void>;
  businessId: string;
  conversationId?: string;
  offerEmail: boolean;
  onContactSaved: () => void;
  onDismissNote: () => void;
}) {
  const [pending, setPending] = useState<FeedbackRating | null>(null);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const time = messageClock(turn.createdAt);
  const label = modeLabel(turn.mode, turn.fromTeam);
  const sources = turn.sources ?? [];
  const revealed = Boolean(turn.feedback);
  const writing = Boolean(turn.streaming);
  const caret = writing ? <span className="stream-caret" aria-hidden="true" /> : null;
  const team = Boolean(turn.fromTeam);

  async function rate(rating: FeedbackRating) {
    if (!turn.messageId || pending || turn.feedback) return;
    setPending(rating);
    setFeedbackError(null);
    try {
      await onRate(turn.messageId, rating);
    } catch (err) {
      setFeedbackError(err instanceof ApiError ? err.message : "Could not save feedback");
    } finally {
      setPending(null);
    }
  }

  return (
    <div className={`group flex gap-3 ${arrive ? "chat-arrive" : ""}`}>
      <span
        className={`font-display mt-1 grid h-8 w-8 shrink-0 place-items-center rounded-lg text-sm ${
          team ? "bg-accent text-white" : "bg-ink text-paper"
        }`}
        aria-hidden="true"
      >
        {team ? "T" : businessInitial(businessName)}
      </span>
      <div className="min-w-0 max-w-[65ch] flex-1">
        {turn.content.trim().length > 0 ? (
          <AnswerBody
            text={turn.content}
            sourceCount={sources.length}
            onCite={onCite}
            caret={caret}
          />
        ) : writing ? (
          <p className="text-base leading-7 text-muted">
            {turn.pending || "Reading your question"}
            {caret}
          </p>
        ) : (
          <p className="text-base leading-7 text-muted">No answer text was returned.</p>
        )}
        {time || label ? (
          <p className="mt-2 flex flex-wrap gap-x-2 text-xs text-muted">
            {time ? <time dateTime={turn.createdAt}>{time}</time> : null}
            {label ? <span>{label}</span> : null}
          </p>
        ) : null}
        {hasFollowupNote(turn) && !turn.noteDismissed ? (
          <HandoffNote
            businessId={businessId}
            conversationId={conversationId}
            note={turn.ticketNote}
            offerEmail={offerEmail && !turn.hasEmail}
            contactSaved={Boolean(turn.contactSaved || turn.hasEmail)}
            onSaved={onContactSaved}
            onDismiss={onDismissNote}
          />
        ) : null}
        {!writing && sources.length > 0 ? (
          <div className="mt-2">
            <button
              type="button"
              aria-expanded={sourcesOpen}
              onClick={onToggleSources}
              className="text-sm text-accent"
            >
              {sourcesOpen
                ? "Hide sources"
                : sources.length === 1
                  ? "1 source"
                  : `${sources.length} sources`}
            </button>
            {sourcesOpen ? (
              <ol className="mt-2 divide-y divide-line border-t border-line">
                {sources.map((source, index) => {
                  const number = index + 1;
                  const active = activeSource === number;
                  return (
                    <li
                      key={`${source.chunk_id}-${number}`}
                      id={`source-${turn.id}-${number}`}
                      tabIndex={-1}
                      className={`scroll-mt-3 px-1 py-2 ${active ? "source-hit rounded-lg" : ""}`}
                    >
                      <p className="text-sm font-medium break-all">{source.filename}</p>
                      <p className="text-xs text-muted">
                        <span className="font-semibold text-accent">{number}</span>{" "}
                        {sourceDetail(source)}
                      </p>
                    </li>
                  );
                })}
              </ol>
            ) : null}
          </div>
        ) : null}
        {!writing && !team && turn.messageId ? (
          <div
            className={
              revealed
                ? "mt-2 flex flex-wrap items-center gap-1"
                : "mt-2 flex flex-wrap items-center gap-1 [@media(hover:hover)]:opacity-0 [@media(hover:hover)]:group-hover:opacity-100 [@media(hover:hover)]:group-focus-within:opacity-100"
            }
          >
            <button
              type="button"
              aria-label="Helpful"
              aria-pressed={turn.feedback === "helpful"}
              disabled={pending !== null || Boolean(turn.feedback)}
              onClick={() => void rate("helpful")}
              className={`grid h-10 w-10 place-items-center rounded-full border disabled:opacity-70 ${
                turn.feedback === "helpful"
                  ? "border-accent bg-accent text-white"
                  : "border-line bg-surface text-ink"
              }`}
            >
              <ThumbsUp size={16} aria-hidden="true" />
            </button>
            <button
              type="button"
              aria-label="Not helpful"
              aria-pressed={turn.feedback === "not_helpful"}
              disabled={pending !== null || Boolean(turn.feedback)}
              onClick={() => void rate("not_helpful")}
              className={`grid h-10 w-10 place-items-center rounded-full border disabled:opacity-70 ${
                turn.feedback === "not_helpful"
                  ? "border-accent bg-accent text-white"
                  : "border-line bg-surface text-ink"
              }`}
            >
              <ThumbsDown size={16} aria-hidden="true" />
            </button>
            {pending ? <span className="text-xs text-muted">Saving</span> : null}
            {turn.feedback ? (
              <span className="text-xs text-muted">
                {turn.feedback === "helpful" ? "Marked helpful" : "Marked not helpful"}
              </span>
            ) : null}
            {feedbackError ? (
              <span role="alert" className="text-xs text-danger">
                {feedbackError}
              </span>
            ) : null}
          </div>
        ) : null}
      </div>
    </div>
  );
}
