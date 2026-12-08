"use client";

import { useEffect, useState } from "react";
import { listBusinesses, type Business } from "@/lib/api";
import { handoffSummary, hasTeamReply } from "@/lib/chat-presentation";
import { starterPrompts } from "@/lib/starters";
import { useBusinessDocuments } from "@/hooks/use-business-documents";
import { useChatThread } from "@/hooks/use-chat-thread";
import { Composer } from "@/components/chat/composer";
import { HandoffNote } from "@/components/chat/handoff-note";
import { MessageList } from "@/components/chat/message-list";
import { ThreadHeader } from "@/components/chat/thread-header";

function documentLine(
  status: "loading" | "ready" | "error",
  count: number,
): string {
  if (status === "loading") return "Checking documents";
  if (status === "error") return "Documents could not be loaded";
  if (count === 0) return "No documents yet";
  if (count === 1) return "1 document";
  return `${count} documents`;
}

function emptyBlurb(
  businessName: string,
  status: "loading" | "ready" | "error",
  count: number,
): string {
  if (status === "ready" && count === 0) {
    return `${businessName} has no documents yet. You can still ask, and a person can follow up.`;
  }
  return `Answers come from the documents for ${businessName}. A citation marks the passage that was used.`;
}

export function ChatThread({
  businessId,
  businessName,
  businesses,
  onBusinessChange,
  switchName,
  onConfirmSwitch,
  onCancelSwitch,
}: {
  businessId: string;
  businessName?: string;
  businesses?: Business[];
  onBusinessChange?: (businessId: string) => void;
  switchName?: string | null;
  onConfirmSwitch?: () => void;
  onCancelSwitch?: () => void;
}) {
  const chat = useChatThread(businessId);
  const documents = useBusinessDocuments(businessId);
  const [fetchedName, setFetchedName] = useState<{ id: string; name: string } | null>(null);
  const [confirmNew, setConfirmNew] = useState(false);
  const [pin, setPin] = useState(0);

  useEffect(() => {
    if (businessName) return;
    let cancelled = false;
    listBusinesses()
      .then((rows) => {
        if (cancelled) return;
        setFetchedName({
          id: businessId,
          name: rows.find((business) => business.id === businessId)?.name ?? "Chat",
        });
      })
      .catch(() => {
        if (!cancelled) setFetchedName({ id: businessId, name: "Chat" });
      });
    return () => {
      cancelled = true;
    };
  }, [businessId, businessName]);

  const name = businessName || (fetchedName?.id === businessId ? fetchedName.name : "") || "Chat";
  const filenames = documents.status === "ready" ? documents.filenames : [];
  const prompts =
    documents.status === "loading" ? [] : starterPrompts(name, filenames);
  const handoff = handoffSummary(chat.thread.turns);
  const teamReplied = hasTeamReply(chat.thread.turns);
  const count = documents.status === "ready" ? documents.filenames.length : 0;

  function send(question: string) {
    setConfirmNew(false);
    setPin((value) => value + 1);
    chat.send(question);
  }

  return (
    <div className="desk-chat flex min-h-0 flex-1 flex-col bg-paper">
      <ThreadHeader
        businessName={name}
        businesses={businesses}
        businessId={businessId}
        documentLine={documentLine(documents.status, count)}
        onBusinessChange={onBusinessChange}
        canStartNew={chat.thread.turns.length > 0 || chat.thread.sending}
        confirmNew={confirmNew}
        sending={chat.thread.sending}
        onAskNew={() => setConfirmNew(true)}
        onCancelNew={() => setConfirmNew(false)}
        onConfirmNew={() => {
          setConfirmNew(false);
          onCancelSwitch?.();
          chat.newChat();
        }}
        switchName={switchName ?? null}
        onCancelSwitch={onCancelSwitch}
        onConfirmSwitch={onConfirmSwitch}
      />
      <MessageList
        turns={chat.thread.turns}
        sending={chat.thread.sending}
        hydrated={chat.hydrated}
        pin={pin}
        businessName={name}
        blurb={emptyBlurb(name, documents.status, count)}
        prompts={prompts}
        onPrompt={send}
        onRate={chat.rate}
      />
      {chat.thread.error ? (
        <div role="alert" className="px-4 pt-3">
          <div className="mx-auto flex w-full max-w-3xl items-start justify-between gap-3 rounded-xl border border-danger/25 bg-surface px-3.5 py-3 text-sm">
            <p className="text-danger">{chat.thread.error}</p>
            {chat.thread.errorKind === "retry" && chat.thread.failedQuestion ? (
              <button
                type="button"
                onClick={() => {
                  setPin((value) => value + 1);
                  chat.retry();
                }}
                className="h-10 shrink-0 rounded-full bg-accent px-3.5 text-sm font-medium text-white"
              >
                Try again
              </button>
            ) : null}
          </div>
        </div>
      ) : null}
      {handoff ? (
        <HandoffNote ticketId={handoff.ticketId} teamReplied={teamReplied} />
      ) : null}
      <Composer sending={chat.thread.sending} onSend={send} />
    </div>
  );
}
