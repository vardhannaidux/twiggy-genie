"use client";

import { ClipboardList, MessageCircle, UserRound, UtensilsCrossed } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { Logo } from "@/components/logo";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

import { useRequireSignIn } from "./session";

const LINKS = [
  { href: "/genie", label: "Genie", icon: MessageCircle },
  { href: "/menu", label: "Menu", icon: UtensilsCrossed },
  { href: "/orders", label: "Orders", icon: ClipboardList },
  { href: "/profile", label: "Profile", icon: UserRound },
];

export function AppShell({ children }: { children: ReactNode }) {
  const { token, me, error, retry } = useRequireSignIn();
  const path = usePathname();
  return (
    <div className="relative flex h-dvh flex-col overflow-hidden">
      <header className="flex h-14 shrink-0 items-center justify-between border-b px-4 sm:px-6">
        <Logo />
        <nav aria-label="Main" className="flex items-center gap-1">
          {LINKS.map(({ href, label, icon: Icon }) => {
            const here = path.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                aria-label={label}
                aria-current={here ? "page" : undefined}
                className={cn(
                  "inline-flex h-10 items-center gap-2 rounded-lg px-2.5 text-[0.95rem] text-muted-foreground transition-colors outline-none hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring/50 sm:px-3",
                  here && "bg-secondary text-foreground",
                )}
              >
                <Icon className="size-[1.125rem]" aria-hidden />
                <span className="hidden sm:inline">{label}</span>
              </Link>
            );
          })}
        </nav>
      </header>
      {token && me ? (
        <div className="flex min-h-0 flex-1 flex-col">{children}</div>
      ) : (
        <div className="m-auto p-6 text-center" role="status">
          {error ? (
            <>
              <p>{error.message}</p>
              <Button className="mt-4" onClick={retry}>
                Try again
              </Button>
            </>
          ) : (
            <p className="text-muted-foreground">Opening your kitchen</p>
          )}
        </div>
      )}
    </div>
  );
}
