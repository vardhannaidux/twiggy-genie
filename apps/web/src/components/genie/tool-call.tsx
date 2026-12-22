"use client";

import { Ban, Check, ChevronDown, CircleAlert, LoaderCircle } from "lucide-react";
import { useState } from "react";

import { RestaurantCard } from "@/components/shop/restaurant";
import { Button } from "@/components/ui/button";
import type { ToolRestaurant } from "@/lib/types";
import { cn } from "@/lib/utils";

import type { ToolRun } from "./use-genie";

const LABELS: Record<string, [running: string, done: string]> = {
  search_restaurants: ["Searching restaurants", "Searched restaurants"],
  get_menu: ["Reading a menu", "Read a menu"],
  add_to_cart: ["Updating your cart", "Updated your cart"],
  view_cart: ["Checking your cart", "Checked your cart"],
  preview_order: ["Preparing your order", "Prepared your order for review"],
  place_order: ["Placing your order", "Sent your confirmation"],
  track_order: ["Checking your order", "Checked your order"],
  cancel_order: ["Cancelling your order", "Cancelled your order"],
};

export function ToolCall({ run }: { run: ToolRun }) {
  const [open, setOpen] = useState(false);
  const [running, done] = LABELS[run.name] ?? [run.name, run.name];
  const failed = run.state === "refused" || run.state === "blocked";
  const Icon = { running: LoaderCircle, ok: Check, refused: CircleAlert, blocked: Ban }[run.state];
  const reason = run.result?.error?.message;
  return (
    <div
      className="animate-in duration-300 fade-in-0 slide-in-from-bottom-1"
      data-testid="tool-call"
      data-tool={run.name}
      data-state={run.state}
    >
      <div className="rounded-lg border">
        <button
          type="button"
          aria-expanded={open}
          onClick={() => setOpen(!open)}
          className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
        >
          <Icon
            className={cn(
              "size-4 shrink-0",
              run.state === "running" && "animate-spin text-saffron",
              run.state === "ok" && "text-mint",
              failed && "text-destructive",
            )}
            aria-hidden
          />
          <span className="min-w-0 flex-1">
            {run.state === "running"
              ? running
              : failed
                ? run.state === "blocked"
                  ? "Stopped by a safety check"
                  : "Refused by Twiggy"
                : done}
            <code className="ml-2 text-xs break-all text-muted-foreground">{run.name}</code>
          </span>
          {run.duration_ms !== undefined && (
            <span className="tabular text-xs text-muted-foreground">{run.duration_ms} ms</span>
          )}
          <ChevronDown
            className={cn("size-4 text-muted-foreground transition-transform", open && "rotate-180")}
            aria-hidden
          />
        </button>
        {failed && reason && <p className="px-3 pb-2.5 text-sm break-words text-muted-foreground">{reason}</p>}
        {open && (
          <div className="space-y-2 border-t p-3 text-xs">
            <Raw label="Sent" value={run.arguments} />
            {run.result && <Raw label="Received" value={run.result} />}
          </div>
        )}
      </div>
      {run.state === "ok" && <Results run={run} />}
    </div>
  );
}

function Raw({ label, value }: { label: string; value: unknown }) {
  return (
    <div>
      <p className="mb-1 text-muted-foreground">{label}</p>
      <pre className="max-h-56 overflow-auto rounded-md bg-background p-2.5 font-mono leading-relaxed break-words whitespace-pre-wrap">
        {JSON.stringify(value, null, 2)}
      </pre>
    </div>
  );
}

const SHOWN = 3;

function Results({ run }: { run: ToolRun }) {
  const [all, setAll] = useState(false);
  const result = run.result ?? {};
  const restaurants: ToolRestaurant[] =
    run.name === "search_restaurants"
      ? (result.restaurants ?? [])
      : run.name === "get_menu" && result.restaurant
        ? [{ ...result.restaurant, dishes: result.dishes?.slice(0, 6) }]
        : [];
  if (!restaurants.length && !result.hidden_unsafe_dishes) return null;
  const shown = all ? restaurants : restaurants.slice(0, SHOWN);
  return (
    <div className="mt-3 space-y-3">
      {shown.map((restaurant, index) => (
        <div key={restaurant.id} className="rise-in" style={{ animationDelay: `${index * 70}ms` }}>
          <RestaurantCard restaurant={restaurant} dishes={restaurant.dishes ?? []} />
        </div>
      ))}
      {restaurants.length > shown.length && (
        <Button variant="outline" size="sm" onClick={() => setAll(true)}>
          Show {restaurants.length - shown.length} more
        </Button>
      )}
      {result.hidden_unsafe_dishes ? (
        <p className="text-sm text-muted-foreground">
          {result.hidden_unsafe_dishes} {result.hidden_unsafe_dishes === 1 ? "dish" : "dishes"} left out because of your
          diet or allergies.
        </p>
      ) : null}
    </div>
  );
}
