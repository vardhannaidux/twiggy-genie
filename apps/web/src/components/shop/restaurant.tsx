"use client";

import { useEffect, useState } from "react";

import { useSession } from "@/components/account/session";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { api, messageOf } from "@/lib/api";
import type { Menu, ToolDish, ToolRestaurant } from "@/lib/types";

import { DishCard, Rating } from "./dish";

/** One restaurant with the dishes that fit. All names are shown as plain text. */
export function RestaurantCard({ restaurant, dishes }: { restaurant: ToolRestaurant; dishes: ToolDish[] }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const open = restaurant.is_open !== false;
  return (
    <article className="rounded-xl border bg-card px-4 pt-4 pb-2" data-testid="restaurant">
      <header className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="text-lg leading-snug font-semibold break-words">{restaurant.name}</h3>
          <p className="mt-0.5 flex flex-wrap items-center gap-x-3 text-sm text-muted-foreground">
            {restaurant.cuisine && <span>{restaurant.cuisine}</span>}
            {restaurant.rating !== undefined && <Rating value={restaurant.rating} />}
            {restaurant.min_eta_minutes ? (
              <span className="tabular">from {restaurant.min_eta_minutes} min</span>
            ) : null}
            {restaurant.distance_km != null && <span className="tabular">{restaurant.distance_km} km</span>}
            {!open && <span className="text-destructive">Closed</span>}
          </p>
        </div>
        <Button variant="ghost" size="sm" className="-mr-2 text-silver" onClick={() => setMenuOpen(true)}>
          Full menu
        </Button>
      </header>
      {dishes.length > 0 && (
        <ul className="mt-2 divide-y border-t">
          {dishes.map((dish) => (
            <DishCard key={dish.id} dish={dish} canOrder={open} />
          ))}
        </ul>
      )}
      {menuOpen && <MenuDialog id={restaurant.id} name={restaurant.name} onClose={() => setMenuOpen(false)} />}
    </article>
  );
}

export function MenuDialog({ id, name, onClose }: { id: string; name: string; onClose: () => void }) {
  const { token } = useSession();
  const [menu, setMenu] = useState<Menu | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    if (!token) return;
    let current = true;
    api.menu(token, id).then(
      (next) => current && setMenu(next),
      (error) => current && setProblem(messageOf(error)),
    );
    return () => {
      current = false;
    };
  }, [token, id]);

  const safe = menu?.dishes.filter((dish) => dish.safe_for_you) ?? [];
  const unsafe = menu?.dishes.filter((dish) => !dish.safe_for_you) ?? [];
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="flex max-h-[85dvh] flex-col gap-0 p-0 sm:max-w-xl">
        <DialogHeader className="border-b p-5 pr-14">
          <DialogTitle className="text-xl leading-snug font-semibold">{name}</DialogTitle>
          <DialogDescription>
            {menu
              ? `${menu.restaurant.cuisine}, ${menu.restaurant.city}. Open ${menu.restaurant.open_hours}.${menu.restaurant.is_open ? "" : " Closed now."}`
              : "Loading the menu"}
          </DialogDescription>
        </DialogHeader>
        <div className="overflow-y-auto overscroll-contain px-5 pb-5">
          {problem && <p className="py-6 text-destructive">{problem}</p>}
          {!menu && !problem && (
            <div className="space-y-3 py-5">
              {[0, 1, 2, 3].map((n) => (
                <Skeleton key={n} className="h-14" />
              ))}
            </div>
          )}
          {menu?.notices.map((notice) => (
            <p key={notice.code} className="mt-4 text-sm text-muted-foreground">
              {notice.message}
            </p>
          ))}
          <ul className="divide-y">
            {safe.map((dish) => (
              <DishCard key={dish.id} dish={dish} canOrder={menu!.restaurant.is_open} />
            ))}
          </ul>
          {unsafe.length > 0 && (
            <section className="mt-6">
              <h4 className="font-semibold">Not for you</h4>
              <p className="text-sm text-muted-foreground">These don&apos;t match your diet or allergies.</p>
              <ul className="mt-1 divide-y">
                {unsafe.map((dish) => (
                  <DishCard key={dish.id} dish={dish} canOrder={false} unsafeReasons={dish.unsafe_reasons} />
                ))}
              </ul>
            </section>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
