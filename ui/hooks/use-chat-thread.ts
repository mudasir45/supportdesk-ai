"use client";

import { useSyncExternalStore } from "react";
import type { FeedbackRating } from "@/lib/api";
import {
  getServerThreadSnapshot,
  getThreadSnapshot,
  rateMessage,
  retryMessage,
  sendMessage,
  startNewChat,
  subscribe,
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
  newChat: () => void;
} {
  const thread = useSyncExternalStore(
    (listener) => subscribe(businessId, listener),
    () => getThreadSnapshot(businessId),
    getServerThreadSnapshot,
  );
  const hydrated = useSyncExternalStore(subscribeHydrated, () => true, () => false);

  return {
    thread,
    hydrated,
    send: (question: string) => {
      void sendMessage(businessId, question);
    },
    retry: () => retryMessage(businessId),
    rate: (messageId: string, rating: FeedbackRating) =>
      rateMessage(businessId, messageId, rating),
    newChat: () => startNewChat(businessId),
  };
}
