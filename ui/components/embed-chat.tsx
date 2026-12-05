"use client";

import { use } from "react";
import { ChatThread } from "@/components/chat-thread";

export function EmbedChat({ params }: { params: Promise<{ businessId: string }> }) {
  const { businessId } = use(params);
  return <ChatThread businessId={businessId} compact />;
}
