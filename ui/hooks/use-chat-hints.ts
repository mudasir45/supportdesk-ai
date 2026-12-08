"use client";

import { useEffect, useState } from "react";
import { fetchChatStarters } from "@/lib/api";

export type ChatHints =
  | { status: "loading" }
  | { status: "ready"; questions: string[]; processedCount: number; documentCount: number }
  | { status: "error" };

export function useChatHints(businessId: string): ChatHints {
  const [state, setState] = useState<{ id: string; hints: ChatHints } | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchChatStarters(businessId)
      .then((payload) => {
        if (cancelled) return;
        setState({
          id: businessId,
          hints: {
            status: "ready",
            questions: payload.questions,
            processedCount: payload.processed_count,
            documentCount: payload.document_count,
          },
        });
      })
      .catch(() => {
        if (!cancelled) setState({ id: businessId, hints: { status: "error" } });
      });
    return () => {
      cancelled = true;
    };
  }, [businessId]);

  if (!state || state.id !== businessId) return { status: "loading" };
  return state.hints;
}
