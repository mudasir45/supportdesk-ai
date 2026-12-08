"use client";

import { useEffect, useSyncExternalStore } from "react";
import type { FeedbackRating } from "@/lib/api";
import { waitingOnTeam } from "@/lib/chat-presentation";
import {
  getServerThreadSnapshot,
  getThreadSnapshot,
  dismissNote,
  markContactSaved,
  rateMessage,
  retryMessage,
  sendMessage,
  startNewChat,
  subscribe,
  syncConversation,
  type Thread,
} from "@/lib/chat-session";

function subscribeHydrated(onStoreChange: () => void): () => void {
  void onStoreChange;
  return () => {};
}

export function useChatThread(businessId: string): {
  thread: Thread;
  hydrated: boolean;
  send: (question: string) => void;
  retry: () => void;
  rate: (messageId: string, rating: FeedbackRating) => Promise<void>;
  saveContact: (turnId: string) => void;
  dismissNote: (turnId: string) => void;
  newChat: () => void;
} {
  const thread = useSyncExternalStore(
    (listener) => subscribe(businessId, listener),
    () => getThreadSnapshot(businessId),
    getServerThreadSnapshot,
  );
  const hydrated = useSyncExternalStore(subscribeHydrated, () => true, () => false);
  const poll = waitingOnTeam(thread.turns);

  useEffect(() => {
    if (!hydrated || !thread.conversationId) return;
    void syncConversation(businessId);
  }, [businessId, hydrated, thread.conversationId]);

  useEffect(() => {
    if (!hydrated || !thread.conversationId || !poll || thread.sending) return;

    const tick = () => {
      if (document.visibilityState === "hidden") return;
      void syncConversation(businessId);
    };
    const timer = window.setInterval(tick, 4000);
    window.addEventListener("focus", tick);
    document.addEventListener("visibilitychange", tick);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("focus", tick);
      document.removeEventListener("visibilitychange", tick);
    };
  }, [businessId, hydrated, thread.conversationId, thread.sending, poll]);

  return {
    thread,
    hydrated,
    send: (question: string) => {
      void sendMessage(businessId, question);
    },
    retry: () => retryMessage(businessId),
    rate: (messageId: string, rating: FeedbackRating) =>
      rateMessage(businessId, messageId, rating),
    saveContact: (turnId: string) => markContactSaved(businessId, turnId),
    dismissNote: (turnId: string) => dismissNote(businessId, turnId),
    newChat: () => startNewChat(businessId),
  };
}
