import { Suspense } from "react";
import { BusinessDashboard } from "@/components/business-dashboard";

export default function BusinessPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <Suspense fallback={<p className="text-sm text-muted">Loading dashboard…</p>}>
      <BusinessDashboard params={params} />
    </Suspense>
  );
}
