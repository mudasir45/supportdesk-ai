"use client";

import { use } from "react";
import { ChatThread } from "@/components/chat-thread";

export function EmbedChat({ params }: { params: Promise<{ businessId: string }> }) {
  const { businessId } = use(params);
  return (
    <div className="flex h-full min-h-0 flex-col">
      <ChatThread businessId={businessId} hideDocumentLine />
    </div>
  );
}
