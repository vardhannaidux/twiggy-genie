"use client";

import { Check, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { useSession } from "@/components/account/session";
import { Button } from "@/components/ui/button";
import { toast } from "@/components/ui/toast";
import { api, messageOf } from "@/lib/api";
import { clock, isActive, JOURNEY, rupees, STATUS } from "@/lib/format";
import type { Order } from "@/lib/types";
import { cn } from "@/lib/utils";

const POLL_MS = 5000;

/** Follows one order. The status always comes from the server. */
export function OrderTracker({ initial, onChange }: { initial: Order; onChange?: (order: Order) => void }) {
  const { token } = useSession();
  const [order, setOrder] = useState(initial);
  const [problem, setProblem] = useState<string | null>(null);
  const [asking, setAsking] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const report = useRef(onChange);
  useEffect(() => {
    report.current = onChange;
  }, [onChange]);

  const active = isActive(order.status);
  useEffect(() => {
    if (!token || !active) return;
    let current = true;
    const look = async () => {
      // A hidden page does not need news, and asking would keep the free database awake.
      if (document.hidden) return;
      try {
        const next = await api.order(token, initial.id);
        if (!current) return;
        setOrder(next);
        setProblem(null);
        report.current?.(next);
      } catch (error) {
        if (current) setProblem(messageOf(error));
      }
    };
    const timer = setInterval(look, POLL_MS);
    document.addEventListener("visibilitychange", look);
    return () => {
      current = false;
      clearInterval(timer);
      document.removeEventListener("visibilitychange", look);
    };
  }, [token, active, initial.id]);

  const cancel = async () => {
    if (!token) return;
    setCancelling(true);
    setProblem(null);
    try {
      const next = await api.cancelOrder(token, order.id);
      setOrder(next);
      toast("Order cancelled");
      report.current?.(next);
    } catch (error) {
      setProblem(messageOf(error));
      await api.order(token, order.id).then(setOrder, () => undefined);
    } finally {
      setCancelling(false);
      setAsking(false);
    }
  };

  const reachedAt = new Map(order.events.map((event) => [event.status, event.at]));
  const steps = order.status === "CANCELLED" ? order.events.map((event) => event.status) : JOURNEY;
  return (
    <section aria-label={`Order from ${order.restaurant_name}`} data-testid="tracker" data-status={order.status}>
      <div aria-live="polite">
        <h2 className="text-xl font-semibold">{STATUS[order.status].label}</h2>
        <p className="text-muted-foreground">{STATUS[order.status].detail}</p>
      </div>
      {active && order.minutes_remaining !== null && (
        <p className="display tabular mt-4 text-5xl">
          {order.minutes_remaining}
          <span className="ml-1.5 text-lg font-medium tracking-normal text-muted-foreground">min to go</span>
        </p>
      )}

      <ol className="mt-5">
        {steps.map((status, index) => {
          const at = reachedAt.get(status);
          const now = status === order.status;
          const cancelled = status === "CANCELLED";
          return (
            <li key={status} className="relative flex gap-3 pb-4 last:pb-0" aria-current={now ? "step" : undefined}>
              {index < steps.length - 1 && (
                <span
                  className={cn(
                    "absolute top-6 bottom-0 left-[0.6875rem] w-0.5",
                    at && reachedAt.has(steps[index + 1]) ? "bg-mint" : "bg-border",
                  )}
                />
              )}
              <span
                className={cn(
                  "flex size-6 shrink-0 items-center justify-center rounded-full border-2",
                  now && active && "pulse-ring",
                  cancelled
                    ? "border-destructive text-destructive"
                    : at
                      ? "border-mint bg-mint text-background"
                      : "border-border",
                )}
              >
                {cancelled ? <X className="size-3.5" /> : at ? <Check className="size-3.5" strokeWidth={3} /> : null}
              </span>
              <span
                className={cn("flex flex-1 justify-between", !at && "text-muted-foreground", now && "font-semibold")}
              >
                {STATUS[status].label}
                {at && <span className="tabular text-sm font-normal text-muted-foreground">{clock(at)}</span>}
              </span>
            </li>
          );
        })}
      </ol>

      <div className="mt-5 border-t pt-4">
        <h3 className="font-semibold break-words">{order.restaurant_name}</h3>
        <ul className="mt-1 text-[0.95rem] text-muted-foreground">
          {order.items.map((item) => (
            <li key={item.dish_id} className="flex justify-between gap-4">
              <span className="min-w-0 break-words">
                {item.quantity} × {item.name}
              </span>
              <span className="tabular">{rupees(item.unit_price * item.quantity)}</span>
            </li>
          ))}
        </ul>
        <p className="mt-2 flex justify-between font-semibold">
          <span>Total</span>
          <span className="tabular">{rupees(order.total)}</span>
        </p>
        <p className="mt-1 text-sm text-muted-foreground">
          {order.delivery_address}. Order {order.id}
        </p>
      </div>

      {problem && (
        <p className="mt-3 text-sm text-destructive" role="alert">
          {problem}
        </p>
      )}
      {order.can_cancel &&
        (asking ? (
          <div className="mt-4 flex gap-2">
            <Button variant="destructive" onClick={cancel} disabled={cancelling}>
              {cancelling ? "Cancelling" : "Yes, cancel it"}
            </Button>
            <Button variant="ghost" onClick={() => setAsking(false)} disabled={cancelling}>
              Keep it
            </Button>
          </div>
        ) : (
          <Button variant="outline" className="mt-4" onClick={() => setAsking(true)}>
            Cancel order
          </Button>
        ))}
    </section>
  );
}
