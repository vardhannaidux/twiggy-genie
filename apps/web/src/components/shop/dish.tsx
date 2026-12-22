"use client";

import { Flame, Minus, Plus, Star, TriangleAlert } from "lucide-react";

import { DishArt } from "@/components/food/dish-art";
import { VegMark } from "@/components/food/veg-mark";
import { Button } from "@/components/ui/button";
import { ALLERGENS, rupees, SPICE } from "@/lib/format";
import type { ToolDish } from "@/lib/types";
import { cn } from "@/lib/utils";

import { useShop } from "./use-shop";

export function Rating({ value }: { value: number }) {
  return (
    <span className="tabular inline-flex items-center gap-1">
      <Star className="size-3.5 fill-current text-silver" aria-hidden />
      <span className="sr-only">Rated</span>
      {value.toFixed(1)}
    </span>
  );
}

function Spice({ level }: { level: number }) {
  if (level === 0) return null;
  return (
    <span className="inline-flex items-center gap-1" title={`Spice ${level} of 5`}>
      <Flame className={cn("size-3.5", level >= 4 && "text-destructive")} aria-hidden />
      {SPICE[level]}
    </span>
  );
}

export function Stepper({ dishId, name, quantity }: { dishId: string; name: string; quantity: number }) {
  const { setQuantity, changing } = useShop();
  const busy = changing !== null;
  return (
    <div
      className="inline-flex h-9 items-center rounded-lg border border-input"
      role="group"
      aria-label={`Quantity of ${name}`}
    >
      <Button
        variant="ghost"
        size="icon-sm"
        disabled={busy}
        aria-label={quantity === 1 ? `Remove ${name}` : `One less ${name}`}
        onClick={() => setQuantity(dishId, quantity - 1)}
      >
        <Minus />
      </Button>
      <span className="tabular min-w-6 text-center font-semibold" aria-live="polite">
        {quantity}
      </span>
      <Button
        variant="ghost"
        size="icon-sm"
        disabled={busy || quantity >= 50}
        aria-label={`One more ${name}`}
        onClick={() => setQuantity(dishId, quantity + 1)}
      >
        <Plus />
      </Button>
    </div>
  );
}

export function DishCard({
  dish,
  canOrder,
  unsafeReasons = [],
}: {
  dish: ToolDish;
  canOrder: boolean;
  unsafeReasons?: string[];
}) {
  const { cart, addDish, changing } = useShop();
  const inCart = cart?.items.find((item) => item.dish_id === dish.id);
  const unsafe = unsafeReasons.length > 0;
  return (
    <li className="group/dish flex items-start gap-3 py-3.5" data-testid="dish" data-dish-id={dish.id}>
      <DishArt name={dish.name} className={cn(unsafe && "opacity-40 grayscale")} />
      <div className={cn("min-w-0 flex-1", unsafe && "text-muted-foreground")}>
        <div className="flex items-start gap-2">
          {dish.veg_type && (
            <span className="mt-1">
              <VegMark type={dish.veg_type} />
            </span>
          )}
          <h4 className="font-semibold break-words">{dish.name}</h4>
        </div>
        <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-sm text-muted-foreground">
          {dish.rating !== undefined && <Rating value={dish.rating} />}
          {dish.spice_level !== undefined && <Spice level={dish.spice_level} />}
          {dish.eta_minutes ? <span className="tabular">{dish.eta_minutes} min</span> : null}
          {dish.allergens?.length ? (
            <span>
              Contains{" "}
              {dish.allergens
                .map((a) => ALLERGENS[a] ?? a)
                .join(", ")
                .toLowerCase()}
            </span>
          ) : null}
        </div>
        {unsafe && (
          <p className="mt-1 flex items-start gap-1.5 text-sm text-destructive">
            <TriangleAlert className="mt-0.5 size-3.5 shrink-0" aria-hidden />
            Not for you: {unsafeReasons.join(" and ")}
          </p>
        )}
      </div>
      <div className="flex shrink-0 flex-col items-end gap-1.5">
        <span className="tabular font-semibold">{rupees(dish.price)}</span>
        {inCart ? (
          <Stepper dishId={dish.id} name={dish.name} quantity={inCart.quantity} />
        ) : (
          !unsafe && (
            <Button
              variant="outline"
              size="sm"
              disabled={!canOrder || changing !== null}
              onClick={() => addDish(dish.id)}
              aria-label={`Add ${dish.name}`}
            >
              {changing === dish.id ? "Adding" : "Add"}
            </Button>
          )
        )}
      </div>
    </li>
  );
}
