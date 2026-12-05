import { Suspense } from "react";
import { EmbedChat } from "@/components/embed-chat";

export default function EmbedPage({
  params,
}: {
  params: Promise<{ businessId: string }>;
}) {
  return (
    <Suspense fallback={<p className="p-4 text-sm text-muted">Loading chat…</p>}>
      <EmbedChat params={params} />
    </Suspense>
  );
}
