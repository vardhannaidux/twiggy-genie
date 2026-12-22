"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { useState, type FormEvent } from "react";

import { useSession } from "@/components/account/session";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { api, messageOf, type SearchParams } from "@/lib/api";
import { CUISINES } from "@/lib/format";
import { cn } from "@/lib/utils";

import { RestaurantCard } from "./restaurant";

// Spicy means 3 or more, as it does for Genie.
const FILTERS: { label: string; params: SearchParams }[] = [
  { label: "Veg only", params: { diet: "veg" } },
  { label: "Spicy", params: { min_spice: 3 } },
  { label: "Within 40 min", params: { max_eta_minutes: 40 } },
  { label: "Rated 4 and up", params: { min_rating: 4 } },
];

const chip =
  "min-h-10 shrink-0 rounded-full border border-input px-3.5 text-[0.95rem] whitespace-nowrap transition-[color,background-color,border-color,scale] outline-none hover:border-silver/60 focus-visible:ring-3 focus-visible:ring-inset focus-visible:ring-ring/60 active:scale-[0.97] aria-pressed:border-silver aria-pressed:bg-silver aria-pressed:font-semibold aria-pressed:text-background";

const plural = (count: number, one: string) => `${count} ${count === 1 ? one : `${one}s`}`;

/** Ordering without the AI, for when it is busy or not wanted. */
export function Browse() {
  const { token, me } = useSession();
  const [typed, setTyped] = useState<SearchParams>({});
  const [on, setOn] = useState<string[]>([]);
  const [cuisine, setCuisine] = useState<string>();

  const params: SearchParams = Object.assign(
    { ...typed, cuisine, limit: 25 },
    ...FILTERS.filter(({ label }) => on.includes(label)).map((filter) => filter.params),
  );
  const {
    data: result,
    error,
    isFetching: busy,
    isPlaceholderData: old,
    refetch,
  } = useQuery({
    queryKey: ["search", params],
    queryFn: () => api.search(token!, params),
    enabled: Boolean(token),
    placeholderData: keepPreviousData,
  });

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setTyped({
      query: String(form.get("query") ?? "").trim() || undefined,
      max_price: Number(form.get("max_price")) || undefined,
    });
  };
  const toggle = (label: string) =>
    setOn((all) => (all.includes(label) ? all.filter((l) => l !== label) : [...all, label]));

  return (
    <section className="min-w-0 flex-1 overflow-y-auto" aria-label="Restaurants">
      <div className="mx-auto w-full max-w-3xl px-4 py-6 sm:px-6">
        <h1 className="display text-3xl sm:text-4xl">Open in {me?.profile.city ?? "your city"}</h1>
        <form onSubmit={submit} className="mt-5 flex items-end gap-2 sm:gap-3" role="search">
          <div className="min-w-0 flex-1">
            <Label htmlFor="query" className="mb-1.5">
              Dish, cuisine or restaurant
            </Label>
            <Input id="query" name="query" maxLength={100} placeholder="Biryani" enterKeyHint="search" />
          </div>
          <div className="w-20 sm:w-28">
            <Label htmlFor="max_price" className="mb-1.5">
              Up to (₹)
            </Label>
            <Input
              id="max_price"
              name="max_price"
              type="number"
              min={1}
              step={1}
              inputMode="numeric"
              placeholder="400"
            />
          </div>
          <Button type="submit" size="lg" className="h-11 max-sm:w-11 max-sm:px-0" aria-label="Search">
            <Search /> <span className="hidden sm:inline">Search</span>
          </Button>
        </form>
        <div
          role="group"
          aria-label="Filters"
          className="-mx-4 mt-4 flex gap-2 overflow-x-auto px-4 pb-1 [scrollbar-width:none] sm:mx-0 sm:flex-wrap sm:px-0"
        >
          {FILTERS.map(({ label }) => (
            <button
              key={label}
              type="button"
              className={chip}
              aria-pressed={on.includes(label)}
              onClick={() => toggle(label)}
            >
              {label}
            </button>
          ))}
          <span className="my-2 w-px shrink-0 bg-border sm:hidden" aria-hidden />
          {CUISINES.map((name) => (
            <button
              key={name}
              type="button"
              className={cn(chip, "sm:text-muted-foreground")}
              aria-pressed={cuisine === name}
              onClick={() => setCuisine(cuisine === name ? undefined : name)}
            >
              {name}
            </button>
          ))}
        </div>

        {error && (
          <div className="mt-6" role="alert">
            <p className="text-destructive">{messageOf(error)}</p>
            <Button variant="outline" className="mt-3" onClick={() => refetch()} disabled={busy}>
              Try again
            </Button>
          </div>
        )}
        <p className="mt-5 text-sm text-muted-foreground" role="status">
          {busy && (old || !result)
            ? "Searching"
            : result &&
              `${plural(result.total, "restaurant")}${result.hidden_unsafe_dishes ? `. ${result.hidden_unsafe_dishes} dishes left out because of your diet or allergies.` : ""}`}
        </p>
        {result?.notices.map((notice) => (
          <p key={notice.code} className="mt-2">
            {notice.message}
          </p>
        ))}
        {result && !old && result.total === 0 && (
          <p className="mt-2 text-muted-foreground">
            {result.similar_restaurants.length
              ? `Did you mean ${result.similar_restaurants.map((r) => r.name).join(" or ")}?`
              : on.length || cuisine
                ? "Nothing fits all of those. Try switching a filter off."
                : "Try a different word or a higher price."}
          </p>
        )}
        <div className={cn("mt-3 space-y-4 transition-opacity", old && "opacity-50")}>
          {busy && !result
            ? [0, 1, 2].map((n) => <Skeleton key={n} className="h-56 rounded-xl" />)
            : result?.restaurants.map((restaurant) => (
                <RestaurantCard key={restaurant.id} restaurant={restaurant} dishes={restaurant.matching_dishes} />
              ))}
        </div>
        {Boolean(result?.total) && (
          <p className="mt-6 text-sm text-muted-foreground">Dish pictures are illustrations, not photographs.</p>
        )}
      </div>
    </section>
  );
}
