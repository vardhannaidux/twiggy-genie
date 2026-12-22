"use client";

import { ClipboardList, MessageCircle, UserRound, UtensilsCrossed } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { Logo, Mark } from "@/components/logo";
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
      <header className="flex h-14 shrink-0 items-center border-b px-4 sm:px-6">
        <Logo />
      </header>
      {/* One set of links: tabs under the thumb on phones, in the header from sm up. */}
      <nav
        aria-label="Main"
        className="order-last grid shrink-0 grid-cols-4 border-t bg-background pb-[env(safe-area-inset-bottom)] sm:absolute sm:top-0 sm:right-6 sm:flex sm:h-14 sm:items-center sm:gap-1 sm:border-0 sm:pb-0 max-sm:[@media(max-height:28rem)]:hidden"
      >
        {LINKS.map(({ href, label, icon: Icon }) => {
          const here = path.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              aria-current={here ? "page" : undefined}
              className={cn(
                "group/tab flex h-14 flex-col items-center justify-center gap-0.5 text-xs text-muted-foreground transition-colors outline-none hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:ring-inset sm:h-10 sm:flex-row sm:gap-2 sm:rounded-lg sm:px-3 sm:text-[0.95rem]",
                here && "text-foreground sm:bg-secondary",
              )}
            >
              <span
                className={cn(
                  "grid h-7 w-14 place-items-center rounded-full transition-colors sm:size-auto",
                  here && "max-sm:bg-primary max-sm:text-primary-foreground",
                )}
              >
                <Icon className="size-[1.125rem]" aria-hidden />
              </span>
              {label}
            </Link>
          );
        })}
      </nav>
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
            <>
              <Mark className="steaming mx-auto size-14" />
              <p className="mt-4 text-muted-foreground">Opening your kitchen</p>
            </>
          )}
        </div>
      )}
    </div>
  );
}
