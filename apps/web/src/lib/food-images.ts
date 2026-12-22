import manifest from "./food-images.json";

export type FoodView = { view: string; alt: string; desktop: string; mobile: string };
export type FoodSet = { dish: string; approved: boolean; disclosure: string; bowl?: string; views: FoodView[] };

/** Set only for local review, so nobody sees images that a person has not approved. */
const previewing = process.env.NEXT_PUBLIC_PREVIEW_UNAPPROVED_IMAGES === "1";

/** Nothing for a dish with no images, or whose images nobody has approved yet. */
export function foodImages(slug: string): FoodSet | null {
  const set = (manifest as Record<string, FoodSet | undefined>)[slug];
  return set && (set.approved || previewing) ? set : null;
}

/** The first of these pictures that may be shown, given as [dish, view]. */
export function foodView(...choices: [dish: string, view: string][]): FoodView | undefined {
  for (const [dish, view] of choices) {
    const found = foodImages(dish)?.views.find((v) => v.view === view);
    if (found) return found;
  }
}
