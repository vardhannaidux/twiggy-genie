"use client";

import { useQuery } from "@tanstack/react-query";

import { useSession } from "@/components/account/session";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { rupees } from "@/lib/format";
import { mealAt } from "@/lib/meals";
import type { Dish, Profile } from "@/lib/types";

type Pick = { dish: Dish; restaurant: string };

/** Two dishes for this time of day. They come from the server's search, so they are open, nearby and safe. */
async function findPicks(token: string, dishes: readonly string[], budget: number | null): Promise<Pick[]> {
  const found = await Promise.all(
    dishes.map(async (query): Promise<Pick | null> => {
      const { restaurants } = await api.search(token, { query, limit: 3, max_price: budget ?? undefined });
      for (const { name: restaurant, matching_dishes } of restaurants) {
        const dish = matching_dishes.find(({ name }) => name.startsWith(query));
        if (dish) return { dish, restaurant };
      }
      return null;
    }),
  );
  return found.filter((pick) => pick !== null).slice(0, 2);
}

export function MealPicks({ profile, onPick }: { profile: Profile; onPick: (text: string) => void }) {
  const { token } = useSession();
  const meal = mealAt(new Date());
  // Only a shortcut, so a failure here is not worth a message.
  const { data: picks, isLoading } = useQuery({
    queryKey: ["meal", meal.name, profile],
    queryFn: () => findPicks(token!, meal.dishes, profile.budget),
    enabled: Boolean(token && profile.city),
  });
  // Holds the place while loading, so the buttons below do not jump.
  if (isLoading) return <div className="mt-6 h-19" aria-hidden />;
  if (!picks?.length) return null;
  return (
    <section className="mt-6 animate-in duration-500 fade-in-0" aria-labelledby="meal-picks">
      <h2 id="meal-picks" className="text-sm text-muted-foreground">
        Good for {meal.name} in {profile.city}
      </h2>
      <ul className="mt-2.5 flex flex-wrap gap-2">
        {picks.map(({ dish, restaurant }) => (
          <li key={dish.id} className="max-w-full">
            <Button
              variant="outline"
              className="max-w-full"
              data-testid="meal-pick"
              onClick={() => onPick(`${dish.name} from ${restaurant}`)}
            >
              <span className="truncate">{dish.name}</span>
              <span className="text-muted-foreground">{rupees(dish.price)}</span>
            </Button>
          </li>
        ))}
      </ul>
    </section>
  );
}
