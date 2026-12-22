"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { useSession } from "@/components/account/session";
import { Button, buttonVariants } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { api, messageOf } from "@/lib/api";
import { rupees, STATUS } from "@/lib/format";
import type { Order } from "@/lib/types";
import { cn } from "@/lib/utils";

import { OrderTracker } from "./order-tracker";

export function OrderList() {
  const { token } = useSession();
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [chosen, setChosen] = useState<string | null>(null);
  useEffect(() => {
    if (!token) return;
    let current = true;
    api.orders(token).then(
      (next) => current && setOrders(next),
      (error) => current && setProblem(messageOf(error)),
    );
    return () => {
      current = false;
    };
  }, [token]);

  const selected = orders?.find((order) => order.id === chosen) ?? orders?.[0];
  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <div className="mx-auto w-full max-w-4xl px-4 py-6 sm:px-6">
        <h1 className="display text-3xl sm:text-4xl">Your orders</h1>
        {problem && (
          <p className="mt-6 text-destructive" role="alert">
            {problem}
          </p>
        )}
        {!orders && !problem && <Skeleton className="mt-6 h-64 rounded-xl" />}
        {orders?.length === 0 && (
          <div className="mt-6">
            <p className="text-muted-foreground">No orders yet. Your first one will be tracked here.</p>
            <Link href="/genie" className={cn(buttonVariants(), "mt-4")}>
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
                  setOrders((all) => all?.map((order) => (order.id === next.id ? next : order)) ?? null)
                }
              />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
