"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Building2, MessagesSquare } from "lucide-react";
import { Suspense, type ReactNode } from "react";

const links = [
  { href: "/businesses", label: "Businesses", icon: Building2 },
  { href: "/chat", label: "Chat", icon: MessagesSquare },
];

function DeskNav() {
  const pathname = usePathname();

  return (
    <nav className="flex gap-1 px-3 pb-4 md:flex-col">
      {links.map((link) => {
        const active =
          link.href === "/chat" ? pathname === "/chat" : pathname.startsWith(link.href);
        const Icon = link.icon;
        return (
          <Link
            key={link.href}
            href={link.href}
            className={`flex items-center gap-2 px-3 py-2 text-sm ${
              active ? "bg-paper text-ink" : "text-muted hover:text-ink"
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

export function Shell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen md:grid md:grid-cols-[220px_1fr]">
      <aside className="border-b border-line bg-surface md:border-r md:border-b-0">
        <div className="px-5 pt-6 pb-4">
          <p className="text-base font-semibold">SupportDesk</p>
          <p className="text-sm text-muted">Owner tools</p>
        </div>
        <Suspense fallback={<p className="px-3 pb-4 text-sm text-muted">Loading navigation…</p>}>
          <DeskNav />
        </Suspense>
      </aside>
      <div className="px-6 py-8 md:px-10">
        <div className="mx-auto max-w-5xl">{children}</div>
      </div>
    </div>
  );
}
