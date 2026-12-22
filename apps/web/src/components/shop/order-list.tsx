"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

import { useSession } from "@/components/account/session";
import { Bowl } from "@/components/food/bowl";
import { Button, buttonVariants } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { api, messageOf } from "@/lib/api";
import { rupees, STATUS } from "@/lib/format";
import type { Order } from "@/lib/types";
import { cn } from "@/lib/utils";

import { OrderTracker } from "./order-tracker";

export function OrderList() {
  const { token } = useSession();
  const queries = useQueryClient();
  const [chosen, setChosen] = useState<string | null>(null);
  // Never shown from an old visit: a status must be the server's latest.
  const { data: orders, error } = useQuery({
    queryKey: ["orders"],
    queryFn: () => api.orders(token!),
    enabled: Boolean(token),
    gcTime: 0,
  });

  const selected = orders?.find((order) => order.id === chosen) ?? orders?.[0];
  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <div className="mx-auto w-full max-w-4xl px-4 py-6 sm:px-6">
        <h1 className="display text-3xl sm:text-4xl">Your orders</h1>
        {error && (
          <p className="mt-6 text-destructive" role="alert">
            {messageOf(error)}
          </p>
        )}
        {!orders && !error && <Skeleton className="mt-6 h-64 rounded-xl" />}
        {orders?.length === 0 && (
          <div className="mt-6 flex flex-col items-center rounded-xl border bg-card px-6 py-14 text-center">
            <Bowl sizes="10rem" className="size-40" />
            <h2 className="mt-6 text-xl font-semibold">No orders yet</h2>
            <p className="mt-1 text-muted-foreground">Your first one will be tracked here, from kitchen to door.</p>
            <Link href="/genie" className={cn(buttonVariants({ size: "lg" }), "mt-6")}>
              Ask Genie
            </Link>
          </div>
        )}
        {selected && orders && (
          <div className="mt-6 grid items-start gap-6 md:grid-cols-[1fr_1.2fr]">
            <ul className="order-2 divide-y rounded-xl border bg-card md:order-1">
              {orders.map((order) => (
                <li key={order.id}>
                  <Button
                    variant="ghost"
                    aria-pressed={order.id === selected.id}
                    className={cn(
                      "h-auto w-full justify-between gap-4 rounded-none px-4 py-3 text-left font-normal whitespace-normal",
                      order.id === selected.id && "bg-secondary",
                    )}
                    onClick={() => setChosen(order.id)}
                  >
                    <span className="min-w-0">
                      <span className="block font-semibold break-words">{order.restaurant_name}</span>
                      <span className="text-sm text-muted-foreground">
                        {new Date(order.placed_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}
                      </span>
                    </span>
                    <span className="shrink-0 text-right">
                      <span className="tabular block">{rupees(order.total)}</span>
                      <span className="text-sm text-muted-foreground">{STATUS[order.status].label}</span>
                    </span>
                  </Button>
                </li>
              ))}
            </ul>
            <div className="order-1 rounded-xl border bg-card p-5 md:order-2">
              <OrderTracker
                key={selected.id}
                initial={selected}
                onChange={(next) =>
                  queries.setQueryData<Order[]>(["orders"], (all) =>
                    all?.map((order) => (order.id === next.id ? next : order)),
                  )
                }
              />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
