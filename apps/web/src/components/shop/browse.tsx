"use client";

import { Search } from "lucide-react";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";

import { useSession } from "@/components/account/session";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { api, messageOf, type SearchParams } from "@/lib/api";
import type { SearchResult } from "@/lib/types";

import { RestaurantCard } from "./restaurant";

/** Ordering without the AI, for when it is busy or not wanted. */
export function Browse() {
  const { token, me } = useSession();
  const [result, setResult] = useState<SearchResult | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(true);
  const latest = useRef(0);

  const load = useCallback(
    (params: SearchParams) => {
      if (!token) return;
      const request = ++latest.current;
      api
        .search(token, { ...params, limit: 25 })
        .then(
          (next) => {
            if (request !== latest.current) return;
            setResult(next);
            setProblem(null);
          },
          (error) => request === latest.current && setProblem(messageOf(error)),
        )
        .finally(() => request === latest.current && setBusy(false));
    },
    [token],
  );
  useEffect(() => load({}), [load]);

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    load({
      query: String(form.get("query") ?? "").trim() || undefined,
      max_price: Number(form.get("max_price")) || undefined,
    });
  };

  return (
    <section className="min-w-0 flex-1 overflow-y-auto" aria-label="Restaurants">
      <div className="mx-auto w-full max-w-3xl px-4 py-6 sm:px-6">
        <h1 className="display text-3xl sm:text-4xl">Open in {me?.profile.city ?? "your city"}</h1>
        <form onSubmit={submit} className="mt-5 flex flex-wrap items-end gap-3" role="search">
          <div className="min-w-48 flex-1">
            <Label htmlFor="query" className="mb-1.5">
              Dish, cuisine or restaurant
            </Label>
            <Input id="query" name="query" maxLength={100} placeholder="Biryani" />
          </div>
          <div className="w-28">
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
          <Button type="submit" size="lg" className="h-11" disabled={busy}>
            <Search /> Search
          </Button>
        </form>

        {problem && (
          <p className="mt-6 text-destructive" role="alert">
            {problem}
          </p>
        )}
        <p className="mt-6 text-sm text-muted-foreground" role="status">
          {busy
            ? "Searching"
            : result &&
              `${result.total} ${result.total === 1 ? "restaurant" : "restaurants"}${result.hidden_unsafe_dishes ? `. ${result.hidden_unsafe_dishes} dishes left out because of your diet or allergies.` : ""}`}
        </p>
        {result?.notices.map((notice) => (
          <p key={notice.code} className="mt-2">
            {notice.message}
          </p>
        ))}
        {result && !busy && result.total === 0 && (
          <p className="mt-2 text-muted-foreground">
            {result.similar_restaurants.length
              ? `Did you mean ${result.similar_restaurants.map((r) => r.name).join(" or ")}?`
              : "Try a different word or a higher price."}
          </p>
        )}
        <div className="mt-3 space-y-4">
          {busy && !result
            ? [0, 1, 2].map((n) => <Skeleton key={n} className="h-56 rounded-xl" />)
            : result?.restaurants.map((restaurant) => (
                <RestaurantCard key={restaurant.id} restaurant={restaurant} dishes={restaurant.matching_dishes} />
              ))}
        </div>
      </div>
    </section>
  );
}
