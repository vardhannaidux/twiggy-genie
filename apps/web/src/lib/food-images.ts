import manifest from "./food-images.json";

export type FoodView = { view: string; alt: string; desktop: string; mobile: string };
export type FoodSet = { dish: string; approved: boolean; disclosure: string; bowl: string; views: FoodView[] };

/** Set only for local review, so nobody sees images that a person has not approved. */
const previewing = process.env.NEXT_PUBLIC_PREVIEW_UNAPPROVED_IMAGES === "1";

export function foodImages(slug: keyof typeof manifest): FoodSet | null {
  const set: FoodSet = manifest[slug];
  return set.approved || previewing ? set : null;
}
