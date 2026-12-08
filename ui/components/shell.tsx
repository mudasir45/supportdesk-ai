"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Building2, MessagesSquare } from "lucide-react";
import { Suspense, type ReactNode } from "react";

const links = [
  { href: "/businesses", label: "Businesses", icon: Building2 },
  { href: "/chat", label: "Chat", icon: MessagesSquare },
];

function DeskNav({ chat }: { chat: boolean }) {
  const pathname = usePathname();

  return (
    <nav className={`flex gap-1 px-3 md:flex-col ${chat ? "pb-2 md:pb-4" : "pb-4"}`}>
      {links.map((link) => {
        const active =
          link.href === "/chat" ? pathname === "/chat" : pathname.startsWith(link.href);
        const Icon = link.icon;
        return (
          <Link
            key={link.href}
            href={link.href}
            className={`flex h-10 items-center gap-2 rounded-lg px-3 text-sm transition-colors ${
              active ? "bg-paper font-medium text-ink" : "text-muted hover:bg-paper hover:text-ink"
            }`}
            aria-current={active ? "page" : undefined}
          >
            <Icon size={16} aria-hidden="true" />
            {link.label}
          </Link>
        );
      })}
    </nav>
  );
}

export function Shell({
  children,
  chat = false,
}: {
  children: ReactNode;
  chat?: boolean;
}) {
  return (
    <div
      className={
        chat
          ? "flex h-dvh flex-col overflow-hidden md:grid md:grid-cols-[220px_minmax(0,1fr)]"
          : "min-h-screen md:grid md:grid-cols-[220px_1fr]"
      }
    >
      <aside className="shrink-0 border-b border-line bg-surface md:border-r md:border-b-0">
        <div className={chat ? "px-4 pt-4 pb-2 md:px-5 md:pt-6 md:pb-5" : "px-5 pt-6 pb-5"}>
          <div className="flex items-center gap-2.5">
            <span
              className="grid h-8 w-8 place-items-center rounded-lg bg-accent text-white"
              aria-hidden="true"
            >
              <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none">
                <path
                  d="M7 3.5h7.2L19 8.2V20a1.5 1.5 0 0 1-1.5 1.5h-10A1.5 1.5 0 0 1 6 20V5a1.5 1.5 0 0 1 1-1.5Z"
                  stroke="currentColor"
                  strokeWidth="1.6"
                />
                <path d="M14 3.8V8h4.2" stroke="currentColor" strokeWidth="1.6" />
                <path d="M9 12h6M9 15.5h4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
              </svg>
            </span>
            <span>
              <p className="text-[15px] font-semibold tracking-[-0.02em]">SupportDesk</p>
              <p className="text-xs text-muted">Documents and chat</p>
            </span>
          </div>
        </div>
        <Suspense fallback={<p className="px-3 pb-4 text-sm text-muted">Loading navigation…</p>}>
          <DeskNav chat={chat} />
        </Suspense>
      </aside>
      {chat ? (
        <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">{children}</div>
      ) : (
        <div className="px-6 py-8 md:px-10">
          <div className="mx-auto max-w-5xl">{children}</div>
        </div>
      )}
    </div>
  );
}
