"use client";

import { useEffect, useState } from "react";
import { listBusinesses, type Business } from "@/lib/api";
import { starterPrompts } from "@/lib/starters";
import { useChatHints } from "@/hooks/use-chat-hints";
import { useChatThread } from "@/hooks/use-chat-thread";
import { Composer } from "@/components/chat/composer";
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
    return `Ask about ${businessName}. Nothing is uploaded yet, so answers may be limited.`;
  }
  return `Ask about ${businessName} — or anything you need clarified.`;
}

export function ChatThread({
  businessId,
  businessName,
  businesses,
  onBusinessChange,
  switchName,
  onConfirmSwitch,
  onCancelSwitch,
  hideDocumentLine = false,
}: {
  businessId: string;
  businessName?: string;
  businesses?: Business[];
  onBusinessChange?: (businessId: string) => void;
  switchName?: string | null;
  onConfirmSwitch?: () => void;
  onCancelSwitch?: () => void;
  hideDocumentLine?: boolean;
}) {
  const chat = useChatThread(businessId);
  const hints = useChatHints(businessId);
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
  const prompts =
    hints.status === "ready" && hints.processedCount > 0
      ? starterPrompts(hints.questions)
      : [];
  const count = hints.status === "ready" ? hints.documentCount : 0;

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
        documentLine={documentLine(hints.status, count)}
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
        hideDocumentLine={hideDocumentLine}
      />
      <MessageList
        turns={chat.thread.turns}
        sending={chat.thread.sending}
        hydrated={chat.hydrated}
        pin={pin}
        businessName={name}
        blurb={emptyBlurb(name, hints.status, hints.status === "ready" ? hints.processedCount : count)}
        prompts={prompts}
        onPrompt={send}
        onRate={chat.rate}
        businessId={businessId}
        conversationId={chat.thread.conversationId}
        onContactSaved={chat.saveContact}
        onDismissNote={chat.dismissNote}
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
      <Composer sending={chat.thread.sending} onSend={send} />
    </div>
  );
}
