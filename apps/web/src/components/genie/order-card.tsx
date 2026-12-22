"use client";

import { ChevronRight } from "lucide-react";
import Link from "next/link";

import { useSession } from "@/components/account/session";
import { isActive, JOURNEY, STATUS } from "@/lib/format";
import { useLiveOrder, useMinutesLeft } from "@/lib/live-order";
import type { Order } from "@/lib/types";
import { cn } from "@/lib/utils";

/** The order's progress inside the chat. It changes by itself as the kitchen works. */
export function OrderCard({ initial }: { initial: Order }) {
  const { token } = useSession();
  const { order, receivedAt } = useLiveOrder(token, initial);
  const minutes = useMinutesLeft(order, receivedAt);
  const reached = JOURNEY.indexOf(order.status);
  const cancelled = order.status === "CANCELLED";
  return (
    <Link
      href="/orders"
      data-testid="order-card"
      data-status={order.status}
      className="block rounded-xl border bg-card p-4 transition-colors outline-none hover:border-silver/40 focus-visible:ring-3 focus-visible:ring-ring/50"
    >
      <span className="flex items-start justify-between gap-3">
        <span className="min-w-0" aria-live="polite">
          <span className="flex items-center gap-2 text-lg font-semibold">
            {isActive(order.status) && <span className="pulse-ring size-2 rounded-full bg-mint" aria-hidden />}
            {STATUS[order.status].label}
          </span>
          <span className="block text-sm break-words text-muted-foreground">
            {order.restaurant_name}. {STATUS[order.status].detail}
          </span>
        </span>
        <span className="flex shrink-0 items-center gap-1 text-sm text-silver">
          {minutes !== null && <span className="tabular">{minutes} min</span>}
          <ChevronRight className="size-4" aria-hidden />
        </span>
      </span>
      {!cancelled && (
        <span className="mt-3.5 flex gap-1.5" aria-hidden>
          {JOURNEY.map((status, index) => (
            <span
              key={status}
              className={cn(
                "h-1 flex-1 rounded-full transition-colors duration-700",
                index <= reached ? "bg-mint" : "bg-border",
              )}
            />
          ))}
        </span>
      )}
    </Link>
  );
}
