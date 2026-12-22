"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";

import { useSession } from "@/components/account/session";
import { isUnreachable } from "@/lib/api";

/** Caches searches, menus and orders. The cart and confirmations never come from a cache. */
export function QueryProvider({ children }: { children: ReactNode }) {
  const { token } = useSession();
  // A new sign-in starts with an empty cache, so nobody sees another person's results.
  return <Cache key={token ?? "none"}>{children}</Cache>;
}

function Cache({ children }: { children: ReactNode }) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            // The server's refusals are final. Only a lost connection is worth another try.
            retry: (count, error) => count < 1 && isUnreachable(error),
            refetchOnWindowFocus: false,
          },
        },
      }),
  );
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
