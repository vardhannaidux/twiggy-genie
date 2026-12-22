"use client";

import { ArrowLeft, Clock, MapPin, ShieldAlert } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { clock, rupees } from "@/lib/format";

import { useShop, type Review } from "./use-shop";

// The second confirmation appears where the first button was, so ignore a stray extra click.
const ARM_DELAY_MS = 1000;

export function OrderReview({ review }: { review: Review }) {
  const { preview } = review;
  // The server answered the first yes by asking again.
  const second = !preview.requires_reconfirmation && preview.reconfirmation_reasons.length > 0;
  const reasons = preview.reconfirmation_reasons.filter((reason) => reason.code !== "NOT_PLACED");
  return (
    <section aria-labelledby="review-title" data-testid="review" data-stage={second ? "second" : "first"}>
      <h2 id="review-title" className="text-xl font-semibold">
        {second ? "Please confirm once more" : "Check your order"}
      </h2>
      <p className="text-muted-foreground">
        {second ? "Nothing has been ordered yet." : `From ${preview.restaurant?.name ?? "the restaurant"}`}
      </p>

      {(second || preview.requires_reconfirmation) && (
        <div
          className="mt-4 flex gap-3 rounded-lg border border-primary/50 bg-primary/10 p-3.5"
          role={second ? "alert" : undefined}
        >
          <ShieldAlert className="mt-0.5 size-5 shrink-0 text-primary" aria-hidden />
          <div className="text-[0.95rem]">
            {reasons.map((reason) => (
              <p key={reason.code}>{reason.message}</p>
            ))}
            {!second && <p className="text-muted-foreground">We&apos;ll ask you to confirm twice.</p>}
          </div>
        </div>
      )}

      <ul className="mt-4 divide-y border-y">
        {preview.items.map((item) => (
          <li key={item.dish_id} className="flex justify-between gap-4 py-2.5">
            <span className="min-w-0 break-words">
              <span className="tabular text-muted-foreground">{item.quantity} × </span>
              {item.name}
            </span>
            <span className="tabular shrink-0">{rupees(item.line_total)}</span>
          </li>
        ))}
      </ul>
      <p className="mt-3 flex items-baseline justify-between">
        <span className="font-semibold">Total</span>
        <span className="tabular text-2xl font-semibold" data-testid="review-total">
          {rupees(preview.total)}
        </span>
      </p>
      <dl className="mt-3 space-y-1.5 text-[0.95rem]">
        <div className="flex items-start gap-2.5">
          <dt>
            <MapPin className="mt-0.5 size-4 text-silver" aria-hidden />
            <span className="sr-only">Deliver to</span>
          </dt>
          <dd className="min-w-0 flex-1 break-words">{preview.delivery_address}</dd>
          <dd>
            <Link
              href="/profile"
              className="rounded-sm text-sm text-silver underline underline-offset-4 outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
            >
              Change<span className="sr-only"> address</span>
            </Link>
          </dd>
        </div>
        {preview.eta_minutes ? (
          <div className="flex items-start gap-2.5">
            <dt>
              <Clock className="mt-0.5 size-4 text-silver" aria-hidden />
              <span className="sr-only">Arrives in</span>
            </dt>
            <dd className="tabular">About {preview.eta_minutes} minutes</dd>
          </div>
        ) : null}
      </dl>
      {preview.notices
        .filter((notice) => !reasons.some((reason) => reason.code === notice.code))
        .map((notice) => (
          <p key={notice.code} className="mt-3 text-sm text-muted-foreground">
            {notice.message}
          </p>
        ))}

      <Actions key={second ? "second" : "first"} second={second} total={preview.total} />
      <p className="mt-3 text-sm text-muted-foreground">
        This price check is good until {clock(preview.expires_at)}. No payment is taken.
      </p>
    </section>
  );
}

function Actions({ second, total }: { second: boolean; total: number }) {
  const { confirm, placing, setReview } = useShop();
  const [armed, setArmed] = useState(!second);
  useEffect(() => {
    if (armed) return;
    const timer = setTimeout(() => setArmed(true), ARM_DELAY_MS);
    return () => clearTimeout(timer);
  }, [armed]);
  const label = second ? `Yes, order for ${rupees(total)}` : `Confirm order, ${rupees(total)}`;
  return (
    <div className="mt-5 flex flex-col gap-2">
      <Button size="lg" onClick={confirm} disabled={!armed || placing} data-testid="confirm-order">
        {placing ? "Placing your order" : label}
      </Button>
      <Button variant="ghost" onClick={() => setReview(null)} disabled={placing}>
        <ArrowLeft /> Back to cart
      </Button>
    </div>
  );
}
