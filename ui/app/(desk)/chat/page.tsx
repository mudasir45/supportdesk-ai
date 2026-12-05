import { Suspense } from "react";
import { ChatPage } from "@/components/chat-page";

export default function Page() {
  return (
    <Suspense fallback={<p className="text-sm text-muted">Loading chat…</p>}>
      <ChatPage />
    </Suspense>
  );
}
