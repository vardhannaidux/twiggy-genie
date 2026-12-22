"use client";

import { ShoppingBag } from "lucide-react";
import { AnimatePresence, domAnimation, LazyMotion, MotionConfig } from "motion/react";
import * as m from "motion/react-m";
import { useState, useSyncExternalStore } from "react";

import { Bowl } from "@/components/food/bowl";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Sheet, SheetContent, SheetDescription, SheetTitle } from "@/components/ui/sheet";
import { rupees } from "@/lib/format";

import { Stepper } from "./dish";
import { OrderReview } from "./order-review";
import { OrderTracker } from "./order-tracker";
import { useShop } from "./use-shop";

/** Cart, then review, then tracking. A column on large screens, a sheet on small ones. */
export function ShopPanel() {
  // Only one of the two may exist, or an order would be tracked twice.
  if (!useIsLarge()) return null;
  return (
    <aside className="hidden w-[23rem] shrink-0 overflow-y-auto border-l bg-card p-6 lg:block" aria-label="Your order">
      <PanelContent />
    </aside>
  );
}

function PanelContent() {
  const { review, placed, setPlaced, problem } = useShop();
  return (
    <>
      {problem && (
        <p role="alert" className="mb-4 rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-[0.95rem]">
          {problem}
        </p>
      )}
      <LazyMotion features={domAnimation} strict>
        <MotionConfig reducedMotion="user">
          <m.div
            key={review ? "review" : placed ? placed.id : "cart"}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.22, ease: "easeOut" }}
          >
            {review ? (
              <OrderReview review={review} />
            ) : placed ? (
              <>
                <OrderTracker key={placed.id} initial={placed} />
                <Button variant="ghost" className="mt-4 w-full" onClick={() => setPlaced(null)}>
                  Start another order
                </Button>
              </>
            ) : (
              <CartView />
            )}
          </m.div>
        </MotionConfig>
      </LazyMotion>
    </>
  );
}

function CartView() {
  const { cart, startReview, placing, changing, clear } = useShop();
  if (!cart?.items.length) {
    return (
      <section data-testid="cart" data-count={0}>
        <h2 className="text-xl font-semibold">Your cart</h2>
        <p className="mt-1 text-muted-foreground">Empty for now. Dishes you add, or ask Genie to add, show up here.</p>
        <Bowl sizes="12rem" className="mx-auto mt-12 size-48 opacity-25 grayscale" />
      </section>
    );
  }
  const unsafe = cart.items.some((item) => item.unsafe_reasons.length);
  return (
    <section data-testid="cart" data-count={cart.items.reduce((sum, item) => sum + item.quantity, 0)}>
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <h2 className="text-xl font-semibold">Your cart</h2>
          <p className="break-words text-muted-foreground">{cart.restaurant?.name}</p>
        </div>
        <Button variant="ghost" size="sm" className="-mr-2" onClick={clear} disabled={changing !== null}>
          Empty
        </Button>
      </div>
      <ul className="mt-3 divide-y border-y">
        <AnimatePresence initial={false}>
          {cart.items.map((item) => (
            <m.li
              key={item.dish_id}
              className="overflow-hidden"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.24, ease: "easeOut" }}
            >
              <div className="py-3">
                <p className="flex justify-between gap-3">
                  <span className="min-w-0 font-medium break-words">{item.name}</span>
                  <span className="tabular shrink-0">{rupees(item.line_total)}</span>
                </p>
                <div className="mt-2 flex items-center justify-between">
                  <span className="tabular text-sm text-muted-foreground">{rupees(item.unit_price)} each</span>
                  <Stepper dishId={item.dish_id} name={item.name} quantity={item.quantity} />
                </div>
                {item.unsafe_reasons.length > 0 && (
                  <p className="mt-1.5 text-sm text-destructive">
                    Remove this: it {item.unsafe_reasons.join(" and ")}.
                  </p>
                )}
              </div>
            </m.li>
          ))}
        </AnimatePresence>
      </ul>
      <p className="mt-4 flex items-baseline justify-between">
        <span className="font-semibold">Total</span>
        {/* The key restarts the little jump whenever the total changes. */}
        <span key={cart.total} className="bump tabular text-2xl font-semibold" data-testid="cart-total">
          {rupees(cart.total)}
        </span>
      </p>
      {cart.eta_minutes ? (
        <p className="tabular text-sm text-muted-foreground">Arrives in about {cart.eta_minutes} minutes</p>
      ) : null}
      {cart.notices.map((notice) => (
        <p key={notice.code} className="mt-2 text-sm text-silver">
          {notice.message}
        </p>
      ))}
      <Button
        size="lg"
        className="mt-5 w-full"
        onClick={startReview}
        disabled={placing || changing !== null || unsafe}
        data-testid="review-order"
      >
        {placing ? "Checking" : "Review order"}
      </Button>
      <p className="mt-2 text-center text-sm text-muted-foreground">You confirm on the next step.</p>
    </section>
  );
}

// Matches Tailwind's lg breakpoint, where the column takes over.
const LARGE = "(min-width: 64rem)";
const useIsLarge = () =>
  useSyncExternalStore(
    (notify) => {
      const query = matchMedia(LARGE);
      query.addEventListener("change", notify);
      return () => query.removeEventListener("change", notify);
    },
    () => matchMedia(LARGE).matches,
    () => true,
  );

/** The bar at the bottom of small screens. It opens by itself when an order needs a yes. */
export function ShopBar() {
  // Hiding the sheet with CSS is not enough: an open one blocks the page behind it.
  return useIsLarge() ? null : <SmallScreenBar />;
}

function SmallScreenBar() {
  const { cart, review, placed, problem } = useShop();
  const [opened, setOpened] = useState(false);
  const attention = review ?? placed;
  const [dismissed, setDismissed] = useState<unknown>(null);
  const open = opened || (attention !== null && dismissed !== attention);
  const count = cart?.items.reduce((sum, item) => sum + item.quantity, 0) ?? 0;
  if (!count && !attention && !problem) return null;
  return (
    <div className="animate-in border-t bg-card px-3 py-2 duration-300 slide-in-from-bottom-4">
      <Button
        size="lg"
        variant={review ? "default" : "secondary"}
        className="w-full justify-between"
        onClick={() => setOpened(true)}
      >
        <span className="inline-flex items-center gap-2">
          <ShoppingBag aria-hidden />
          {review ? "Check your order" : count ? "View cart" : placed ? "Track order" : "Something went wrong"}
        </span>
        {(count > 0 || review) && (
          <span key={count} className="bump tabular">
            {count} {count === 1 ? "item" : "items"}, {rupees(review?.preview.total ?? cart?.total ?? 0)}
          </span>
        )}
      </Button>
      <Sheet
        open={open}
        onOpenChange={(next) => {
          setOpened(next);
          if (!next) setDismissed(attention);
        }}
      >
        <SheetContent
          side="bottom"
          className="max-h-[88dvh] overflow-y-auto overscroll-contain rounded-t-2xl p-5 pb-[max(1.25rem,env(safe-area-inset-bottom))]"
        >
          <SheetTitle className="sr-only">Your order</SheetTitle>
          <SheetDescription className="sr-only">Cart, order review and tracking</SheetDescription>
          <div>
            <PanelContent />
          </div>
        </SheetContent>
      </Sheet>
    </div>
  );
}

export function ReplaceCartDialog() {
  const { conflict, resolveConflict, cart } = useShop();
  return (
    <Dialog open={conflict !== null} onOpenChange={(open) => !open && resolveConflict(false)}>
      <DialogContent showCloseButton={false} className="gap-4 p-6">
        <DialogHeader>
          <DialogTitle className="text-xl font-semibold">Start a new cart?</DialogTitle>
          <DialogDescription className="text-base">
            Your cart has dishes from {cart?.restaurant?.name ?? "another restaurant"}. An order comes from one
            restaurant, so adding this dish empties it first.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter className="m-0 border-0 bg-transparent p-0">
          <Button variant="ghost" onClick={() => resolveConflict(false)}>
            Keep my cart
          </Button>
          <Button onClick={() => resolveConflict(true)}>Replace cart</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
