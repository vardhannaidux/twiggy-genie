import { z } from "zod";

import type { Diet, Profile, ProfileInput } from "./types";

// These mirror the server's limits so mistakes show next to the field. The server still decides.
const MAX_BUDGET = 1_000_000;

const account = {
  email: z.email("Enter an email address, such as name@example.com"),
};
const taste = {
  diet: z.enum(["veg", "eggetarian", "jain", "nonveg"], { error: "Choose what you eat" }),
  allergens: z.array(z.string()),
  other: z.string().max(200, "Keep this under 200 characters"),
  city: z.string().min(1, "Choose your city"),
  address: z.string().max(160, "Keep this under 160 characters"),
  budget: z.string().refine((value) => value === "" || (/^\d+$/.test(value) && +value >= 1 && +value <= MAX_BUDGET), {
    error: "Use whole rupees, from 1 to 10,00,000, or leave it empty",
  }),
};

export const loginSchema = z.object({ ...account, password: z.string().min(1, "Enter your password").max(128) });
export const tasteSchema = z.object(taste);
export const signupSchema = z.object({
  ...account,
  password: z.string().min(8, "Use at least 8 characters").max(128, "Use at most 128 characters"),
  ...taste,
});

export type LoginValues = z.infer<typeof loginSchema>;
export type SignupValues = z.infer<typeof signupSchema>;
export type TasteValues = z.infer<typeof tasteSchema>;

/** What the form shows at first. Diet has no default, so nobody is given one by accident. */
export const tasteDefaults = (profile?: Profile) => ({
  diet: profile?.diet as Diet,
  allergens: profile?.allergens.map(String) ?? [],
  other: profile?.unverified_allergens.join(", ") ?? "",
  city: profile?.city ?? "",
  address: profile?.address ?? "",
  budget: profile?.budget ? String(profile.budget) : "",
});

export function toProfile({ diet, allergens, other, city, address, budget }: TasteValues): ProfileInput {
  const typed = other
    .split(",")
    .map((name) => name.trim())
    .filter(Boolean);
  return {
    diet,
    allergens: [...allergens, ...typed],
    city: city || null,
    address: address.trim() || null,
    budget: Number(budget) || null,
  };
}
