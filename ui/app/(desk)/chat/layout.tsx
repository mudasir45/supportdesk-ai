import type { ReactNode } from "react";
import { Shell } from "@/components/shell";

export default function ChatLayout({ children }: { children: ReactNode }) {
  return <Shell chat>{children}</Shell>;
}
